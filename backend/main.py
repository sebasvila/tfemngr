"""FastAPI application entry point."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse

from backend import __version__
from backend.api.deps import require_superuser
from backend.api.health import router as health_router
from backend.api.metrics import router as metrics_router
from backend.api.v1 import api_router
from backend.config import Settings
from backend.config import settings as base_settings
from backend.modules.admin.service import AdminSettingsService
from backend.modules.committees.service import CommitteeService
from backend.modules.directory.service import DirectoryService
from backend.modules.dossier.hooks import (
    DossierApprovalHook,
    SubmissionNotificationHook,
    reconcile_exceptional_approval,
)
from backend.modules.dossier.service import DossierService
from backend.modules.enrolment.eligibility_apply import register_eligibility_handler
from backend.modules.enrolment.enrolment_apply import register_enrolment_handler
from backend.modules.enrolment.service import EnrolmentService
from backend.modules.identity.service import AuthService
from backend.modules.identity.user_admin import UserAdminService
from backend.modules.notifications.service import OutboxService
from backend.modules.people.service import PeopleService
from backend.modules.reference.service import ReferenceDataService
from backend.modules.registrar.import_service import RegistrarImportService
from backend.modules.registrar.inscription_apply import register_inscription_handler
from backend.modules.registrar.onboarding_apply import register_onboarding_handlers
from backend.modules.registrar.service import RegistrarService
from backend.modules.reviews.service import ReviewService
from backend.modules.scheduling.service import SchedulingService
from backend.modules.submissions.service import SubmissionService
from backend.modules.theses.service import ThesisService
from backend.modules.topics.service import TopicService
from backend.platform.db import Database
from backend.platform.errors import (
    install_exception_handlers,
    install_problem_openapi_components,
)
from backend.platform.logging import RequestIdMiddleware, configure_logging
from backend.platform.metrics import MetricsRegistry
from backend.platform.origin import OriginCheckMiddleware
from backend.platform.query_count import QueryCountMiddleware
from backend.platform.rate_limit import SlidingWindowRateLimiter
from backend.platform.schema import require_current_schema

logger = logging.getLogger(__name__)
register_onboarding_handlers()
register_eligibility_handler()
register_enrolment_handler()
register_inscription_handler()


def create_app(app_settings: Settings | None = None) -> FastAPI:
    """Build the API application.

    The factory keeps database and settings ownership explicit, which lets
    tests start an isolated application against a temporary migrated database.
    """

    active_settings = app_settings or base_settings
    configure_logging(active_settings.log_level)
    database = Database(active_settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        started = False
        try:
            schema = require_current_schema(database)
            logger.info(
                "api started",
                extra={
                    "environment": active_settings.environment,
                    "schema_revision": schema.head_revision,
                },
            )
            started = True
            yield
        finally:
            database.dispose()
            if started:
                logger.info("api stopped")

    application = FastAPI(
        title=active_settings.app_name,
        version=__version__,
        description="Degree and master thesis management API.",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    rate_limiter = SlidingWindowRateLimiter(
        limit=active_settings.login_rate_limit_attempts,
        window_seconds=active_settings.login_rate_limit_window_seconds,
    )
    application.state.settings = active_settings
    application.state.database = database
    application.state.metrics = MetricsRegistry()
    application.state.rate_limiter = rate_limiter
    application.state.auth_service = AuthService(database, active_settings, rate_limiter)
    application.state.user_admin_service = UserAdminService(database, active_settings)
    application.state.directory_service = DirectoryService(database, active_settings)
    application.state.committee_service = CommitteeService(
        database,
        timezone=active_settings.timezone,
    )
    application.state.reference_service = ReferenceDataService(database)
    application.state.scheduling_service = SchedulingService(
        database,
        timezone=active_settings.timezone,
        public_base_url=active_settings.public_base_url,
    )
    application.state.admin_settings_service = AdminSettingsService(database)
    application.state.people_service = PeopleService(database, active_settings)
    application.state.topic_service = TopicService(database)
    application.state.thesis_service = ThesisService(
        database,
        timezone=active_settings.timezone,
    )
    application.state.enrolment_service = EnrolmentService(database, active_settings)
    application.state.submission_service = SubmissionService(
        database,
        active_settings,
        hook=SubmissionNotificationHook(
            timezone=active_settings.timezone,
            max_attempts=active_settings.outbox_max_attempts,
        ),
    )
    application.state.review_service = ReviewService(
        database,
        approval_hook=DossierApprovalHook(
            timezone=active_settings.timezone,
            max_attempts=active_settings.outbox_max_attempts,
        ),
        reconciliation_hook=reconcile_exceptional_approval,
    )
    application.state.dossier_service = DossierService(database, active_settings)
    application.state.registrar_service = RegistrarService(database)
    application.state.registrar_import_service = RegistrarImportService(
        database,
        active_settings,
    )
    application.state.outbox_service = OutboxService(
        database,
        max_attempts=active_settings.outbox_max_attempts,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    application.add_middleware(
        OriginCheckMiddleware,
        allowed_origins=set(active_settings.cors_origins),
    )
    if active_settings.environment in {"development", "test"}:
        application.add_middleware(QueryCountMiddleware, database=database)
    application.add_middleware(RequestIdMiddleware)

    @application.get("/api/openapi.json", include_in_schema=False)
    def protected_openapi(
        _actor: object = Depends(require_superuser),
    ) -> JSONResponse:
        return JSONResponse(application.openapi())

    @application.get("/api/docs", include_in_schema=False)
    def protected_docs(
        _actor: object = Depends(require_superuser),
    ) -> object:
        return get_swagger_ui_html(
            openapi_url="/api/openapi.json",
            title=f"{active_settings.app_name} API",
        )

    install_exception_handlers(application)
    install_problem_openapi_components(application)
    application.include_router(health_router)
    application.include_router(metrics_router)
    application.include_router(api_router)
    return application


app = create_app()
