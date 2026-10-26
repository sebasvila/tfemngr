"""Liveness and readiness endpoints used by containers and the SPA."""

from __future__ import annotations

import logging
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from backend import __version__
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, problem_document, problem_response
from backend.platform.schema import inspect_schema

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Stable response shape for liveness checks."""

    status: Literal["ok"] = "ok"
    service: Literal["api"] = "api"
    version: str


class ReadinessChecks(BaseModel):
    """Subsystems that must be ready before traffic is accepted."""

    database: Literal["ok"] = "ok"
    schema_revision: str


class ReadinessResponse(HealthResponse):
    """Readiness response with the checks that passed."""

    checks: ReadinessChecks


@router.get(
    "/health/live",
    response_model=HealthResponse,
    summary="Liveness probe",
    responses={503: problem_document(503, "The API process is not serving requests.")},
)
def live() -> HealthResponse:
    """Return success while the API process is serving requests."""

    return HealthResponse(version=__version__)


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe",
    responses={503: problem_document(503, "The database or schema is not ready.")},
)
def ready(request: Request) -> ReadinessResponse | JSONResponse:
    """Return success when the database is reachable at the expected schema head."""

    database: Database = request.app.state.database
    try:
        database.ping()
        schema = inspect_schema(database)
    except Exception:
        logger.exception("readiness database check failed")
        return problem_response(
            request,
            status_code=503,
            code=ErrorCode.NOT_READY,
            title="Service not ready",
            detail="The database is not reachable.",
        )

    if not schema.is_current:
        return problem_response(
            request,
            status_code=503,
            code=ErrorCode.NOT_READY,
            title="Service not ready",
            detail=(
                "The database schema is not current. "
                "Run the migration step before accepting traffic."
            ),
        )

    return ReadinessResponse(
        version=__version__,
        checks=ReadinessChecks(schema_revision=schema.head_revision),
    )
