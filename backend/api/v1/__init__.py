"""Versioned API router."""

from __future__ import annotations

from fastapi import APIRouter

from backend.api.v1.admin import router as admin_router
from backend.api.v1.auth import router as auth_router
from backend.api.v1.committees import router as committees_router
from backend.api.v1.directory import router as directory_router
from backend.api.v1.dossier import router as dossier_router
from backend.api.v1.enrolment import router as enrolment_router
from backend.api.v1.outbox import router as outbox_router
from backend.api.v1.overview import router as overview_router
from backend.api.v1.people import router as people_router
from backend.api.v1.reference import router as reference_router
from backend.api.v1.registrar import router as registrar_router
from backend.api.v1.reviews import router as reviews_router
from backend.api.v1.scheduling import router as scheduling_router
from backend.api.v1.settings import router as settings_router
from backend.api.v1.submissions import router as submissions_router
from backend.api.v1.system import router as system_router
from backend.api.v1.theses import router as theses_router
from backend.api.v1.topics import router as topics_router
from backend.platform.errors import COMMON_ERROR_RESPONSES

api_router = APIRouter(prefix="/api/v1", responses=COMMON_ERROR_RESPONSES)
api_router.include_router(auth_router)
api_router.include_router(admin_router)
api_router.include_router(committees_router)
api_router.include_router(directory_router)
api_router.include_router(dossier_router)
api_router.include_router(enrolment_router)
api_router.include_router(outbox_router)
api_router.include_router(reference_router)
api_router.include_router(registrar_router)
api_router.include_router(reviews_router)
api_router.include_router(scheduling_router)
api_router.include_router(settings_router)
api_router.include_router(submissions_router)
api_router.include_router(people_router)
api_router.include_router(topics_router)
api_router.include_router(theses_router)
api_router.include_router(overview_router)
api_router.include_router(system_router)
