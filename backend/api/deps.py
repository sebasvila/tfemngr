"""Shared FastAPI dependencies and session helpers."""

from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.admin.service import AdminSettingsService
from backend.modules.committees.service import CommitteeService
from backend.modules.directory.service import DirectoryService
from backend.modules.dossier.service import DossierService
from backend.modules.enrolment.service import EnrolmentService
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission, Role
from backend.modules.identity.service import AuthService, IssuedSession
from backend.modules.identity.tokens import tokens_equal
from backend.modules.identity.user_admin import UserAdminService
from backend.modules.notifications.service import OutboxService
from backend.modules.oversight.service import CommitteeDefenceService
from backend.modules.people.service import PeopleService
from backend.modules.reference.service import ReferenceDataService
from backend.modules.registrar.import_service import RegistrarImportService
from backend.modules.registrar.service import RegistrarService
from backend.modules.reviews.service import ReviewService
from backend.modules.scheduling.service import SchedulingService
from backend.modules.submissions.service import SubmissionService
from backend.modules.theses.service import ThesisService
from backend.modules.topics.service import TopicService
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException


def get_database(request: Request) -> Database:
    database: Database = request.app.state.database
    return database


def get_app_settings(request: Request) -> Settings:
    app_settings: Settings = request.app.state.settings
    return app_settings


def get_auth_service(request: Request) -> AuthService:
    service: AuthService = request.app.state.auth_service
    return service


def get_user_admin_service(request: Request) -> UserAdminService:
    service: UserAdminService = request.app.state.user_admin_service
    return service


def get_directory_service(request: Request) -> DirectoryService:
    service: DirectoryService = request.app.state.directory_service
    return service


def get_committee_service(request: Request) -> CommitteeService:
    service: CommitteeService = request.app.state.committee_service
    return service


def get_reference_service(request: Request) -> ReferenceDataService:
    service: ReferenceDataService = request.app.state.reference_service
    return service


def get_scheduling_service(request: Request) -> SchedulingService:
    service: SchedulingService = request.app.state.scheduling_service
    return service


def get_admin_settings_service(request: Request) -> AdminSettingsService:
    service: AdminSettingsService = request.app.state.admin_settings_service
    return service


def get_people_service(request: Request) -> PeopleService:
    service: PeopleService = request.app.state.people_service
    return service


def get_outbox_service(request: Request) -> OutboxService:
    service: OutboxService = request.app.state.outbox_service
    return service


def get_topic_service(request: Request) -> TopicService:
    service: TopicService = request.app.state.topic_service
    return service


def get_thesis_service(request: Request) -> ThesisService:
    service: ThesisService = request.app.state.thesis_service
    return service


def get_committee_defence_service(request: Request) -> CommitteeDefenceService:
    return CommitteeDefenceService(request.app.state.database)


def get_registrar_service(request: Request) -> RegistrarService:
    service: RegistrarService = request.app.state.registrar_service
    return service


def get_enrolment_service(request: Request) -> EnrolmentService:
    service: EnrolmentService = request.app.state.enrolment_service
    return service


def get_submission_service(request: Request) -> SubmissionService:
    service: SubmissionService = request.app.state.submission_service
    return service


def get_review_service(request: Request) -> ReviewService:
    service: ReviewService = request.app.state.review_service
    return service


def get_dossier_service(request: Request) -> DossierService:
    service: DossierService = request.app.state.dossier_service
    return service


def get_registrar_import_service(request: Request) -> RegistrarImportService:
    service: RegistrarImportService = request.app.state.registrar_import_service
    return service


def get_read_session(request: Request) -> Iterator[Session]:
    """Yield a query-only session for read endpoints."""

    database = get_database(request)
    with database.read_session() as session:
        yield session


def no_store(response: Response) -> None:
    """Prevent browser and intermediary caching of account responses."""

    response.headers["Cache-Control"] = "no-store"


def get_request_context(request: Request) -> RequestContext:
    """Capture safe request metadata for session and audit records."""

    client = request.client
    return RequestContext(
        request_id=getattr(request.state, "request_id", None),
        ip_address=client.host if client is not None else None,
        user_agent=request.headers.get("user-agent"),
    )


def get_current_actor(
    request: Request,
    auth: Annotated[AuthService, Depends(get_auth_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> Actor:
    """Resolve the browser session into an actor, allowing limited sessions."""

    settings = get_app_settings(request)
    raw_token = request.cookies.get(settings.session_cookie_name)
    actor = auth.authenticate(raw_token, context)
    request.state.actor_user_id = actor.user_id
    return actor


def require_full_actor(actor: Annotated[Actor, Depends(get_current_actor)]) -> Actor:
    """Reject sessions that still require a password change or MFA step."""

    if actor.user.must_change_password:
        raise ProblemException(
            status_code=403,
            code=ErrorCode.PASSWORD_CHANGE_REQUIRED,
            detail="Change the password before continuing.",
        )
    if actor.mfa_required and not actor.user.mfa_enabled:
        raise ProblemException(
            status_code=403,
            code=ErrorCode.MFA_REQUIRED,
            detail="Complete multi-factor setup before continuing.",
        )
    if actor.user.mfa_enabled and not actor.session.mfa_verified:
        raise ProblemException(
            status_code=403,
            code=ErrorCode.MFA_REQUIRED,
            detail="Complete multi-factor verification before continuing.",
        )
    return actor


def require_csrf(
    request: Request,
    actor: Annotated[Actor, Depends(get_current_actor)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> Actor:
    """Validate the session-bound double-submit CSRF token."""

    header_token = request.headers.get(settings.csrf_header_name, "")
    cookie_token = request.cookies.get(settings.csrf_cookie_name, "")
    expected = actor.session.csrf_token
    if (
        not header_token
        or not cookie_token
        or not tokens_equal(header_token, expected)
        or not tokens_equal(cookie_token, expected)
    ):
        raise ProblemException(
            status_code=403,
            code=ErrorCode.CSRF_INVALID,
            detail="The request could not be verified. Refresh the page and try again.",
        )
    return actor


def require_full_csrf(
    actor: Annotated[Actor, Depends(require_full_actor)],
    csrf_actor: Annotated[Actor, Depends(require_csrf)],
) -> Actor:
    """Require both a fully usable session and a valid CSRF token."""

    del csrf_actor
    return actor


def require_permission(
    permission: Permission,
) -> Callable[..., Actor]:
    """Build a dependency that requires a specific permission."""

    def dependency(actor: Annotated[Actor, Depends(require_full_actor)]) -> Actor:
        if permission not in actor.permissions:
            raise ProblemException(
                status_code=403,
                code=ErrorCode.NOT_AUTHORIZED,
                detail="You do not have permission to perform this action.",
            )
        return actor

    return dependency


def require_permission_mutation(
    permission: Permission,
) -> Callable[..., Actor]:
    """Require a permission and a valid CSRF token for a state-changing route."""

    def dependency(
        actor: Annotated[Actor, Depends(require_permission(permission))],
        csrf_actor: Annotated[Actor, Depends(require_csrf)],
    ) -> Actor:
        del csrf_actor
        return actor

    return dependency


def set_session_cookies(
    response: Response,
    *,
    settings: Settings,
    issued: IssuedSession,
) -> None:
    """Attach the HttpOnly session cookie and readable CSRF cookie."""

    max_age = settings.session_ttl_minutes * 60
    response.set_cookie(
        settings.session_cookie_name,
        issued.session_token,
        max_age=max_age,
        secure=settings.secure_cookies,
        samesite=settings.cookie_samesite,
        path="/",
        httponly=True,
    )
    response.set_cookie(
        settings.csrf_cookie_name,
        issued.csrf_token,
        max_age=max_age,
        secure=settings.secure_cookies,
        samesite=settings.cookie_samesite,
        path="/",
        httponly=False,
    )


def clear_session_cookies(response: Response, *, settings: Settings) -> None:
    """Remove both browser cookies after logout."""

    for name in (settings.session_cookie_name, settings.csrf_cookie_name):
        response.delete_cookie(
            name,
            path="/",
            secure=settings.secure_cookies,
            samesite=settings.cookie_samesite,
        )


def actor_has_role(actor: Actor, role: Role) -> bool:
    """Return whether an actor has a role. Kept next to authorization helpers."""

    return role in actor.roles


def require_superuser(
    actor: Annotated[Actor, Depends(require_full_actor)],
) -> Actor:
    """Restrict technical surfaces to a fully authenticated superuser."""

    if not actor.is_superuser:
        raise ProblemException(
            status_code=403,
            code=ErrorCode.NOT_AUTHORIZED,
            detail="You do not have permission to access the API reference.",
        )
    return actor
