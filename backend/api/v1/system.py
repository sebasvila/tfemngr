"""System metadata used by the SPA health and version view."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from backend import __version__
from backend.api.deps import get_app_settings, require_superuser
from backend.platform.errors import problem_document
from backend.shared.time import utc_now

router = APIRouter(prefix="/system", tags=["system"])


class SystemInfo(BaseModel):
    """Runtime identity exposed to the browser shell."""

    name: str
    version: str
    environment: str
    api_version: Literal["v1"] = "v1"
    server_time: datetime


@router.get(
    "/info",
    response_model=SystemInfo,
    summary="System and API version information",
    responses={500: problem_document(500, "The API could not produce version information.")},
)
def system_info(
    request: Request,
    _actor: Annotated[object, Depends(require_superuser)],
) -> SystemInfo:
    """Return the deployment identity and the server's UTC clock."""

    app_settings = get_app_settings(request)
    return SystemInfo(
        name=app_settings.app_name,
        version=__version__,
        environment=app_settings.environment,
        server_time=utc_now(),
    )
