"""RFC 9457 problem responses and the shared API error catalogue."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from enum import StrEnum
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.platform.logging import get_request_id

logger = logging.getLogger(__name__)

PROBLEM_CONTENT_TYPE = "application/problem+json"


class ErrorCode(StrEnum):
    """Stable machine-readable codes shared by the API and the SPA."""

    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_AUTHENTICATED = "NOT_AUTHENTICATED"
    NOT_AUTHORIZED = "NOT_AUTHORIZED"
    AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"
    CSRF_INVALID = "CSRF_INVALID"
    MFA_REQUIRED = "MFA_REQUIRED"
    MFA_INVALID = "MFA_INVALID"
    MFA_NOT_REQUIRED = "MFA_NOT_REQUIRED"
    PASSWORD_CHANGE_REQUIRED = "PASSWORD_CHANGE_REQUIRED"
    PASSWORD_POLICY = "PASSWORD_POLICY"
    INVALID_TOKEN = "INVALID_TOKEN"
    LAST_SUPERUSER = "LAST_SUPERUSER"
    ROLE_NOT_ASSIGNABLE = "ROLE_NOT_ASSIGNABLE"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    CONFLICT = "CONFLICT"
    STALE_VERSION = "STALE_VERSION"
    RATE_LIMITED = "RATE_LIMITED"
    NOT_READY = "NOT_READY"
    IMPORT_HANDLER_NOT_READY = "IMPORT_HANDLER_NOT_READY"
    COMMITTEE_ALREADY_ASSIGNED = "COMMITTEE_ALREADY_ASSIGNED"
    COMMITTEE_TRIGGER_INVALID = "COMMITTEE_TRIGGER_INVALID"
    COMMITTEE_ISSUE_NOT_ACCEPTED = "COMMITTEE_ISSUE_NOT_ACCEPTED"
    COMMITTEE_ISSUE_NOT_OPEN = "COMMITTEE_ISSUE_NOT_OPEN"
    COMMITTEE_ISSUE_ALREADY_FILED = "COMMITTEE_ISSUE_ALREADY_FILED"
    COMMITTEE_ISSUE_CUTOFF_PASSED = "COMMITTEE_ISSUE_CUTOFF_PASSED"
    COMMITTEE_REPLACEMENT_NOT_ACCEPTED = "COMMITTEE_REPLACEMENT_NOT_ACCEPTED"
    COMMITTEE_REPLACEMENT_NOT_PENDING = "COMMITTEE_REPLACEMENT_NOT_PENDING"
    COMMITTEE_REPLACEMENT_ALREADY_PENDING = "COMMITTEE_REPLACEMENT_ALREADY_PENDING"
    COMMITTEE_REPLACEMENT_MODE_CHANGE_NOT_ALLOWED = "COMMITTEE_REPLACEMENT_MODE_CHANGE_NOT_ALLOWED"
    SCHEDULING_RUN_IN_PROGRESS = "SCHEDULING_RUN_IN_PROGRESS"
    SCHEDULING_NO_TARGETS = "SCHEDULING_NO_TARGETS"
    SCHEDULING_CONFIGURATION = "SCHEDULING_CONFIGURATION"
    SCHEDULING_TRIGGER_INVALID = "SCHEDULING_TRIGGER_INVALID"
    COMMITTEE_MISSING = "COMMITTEE_MISSING"
    SCHEDULING_RUN_NOT_COMPLETED = "SCHEDULING_RUN_NOT_COMPLETED"
    APPOINTMENT_NOT_PROVISIONAL = "APPOINTMENT_NOT_PROVISIONAL"
    APPOINTMENT_NOT_CONFIRMED = "APPOINTMENT_NOT_CONFIRMED"
    APPOINTMENT_TERMINAL = "APPOINTMENT_TERMINAL"
    APPOINTMENT_STALE = "APPOINTMENT_STALE"
    APPOINTMENT_CONSTRAINT_VIOLATED = "APPOINTMENT_CONSTRAINT_VIOLATED"
    SLOT_PATTERN_LOCKED = "SLOT_PATTERN_LOCKED"
    BLACKOUT_CONFLICTS_CONFIRMED = "BLACKOUT_CONFLICTS_CONFIRMED"
    ROOM_CAPACITY_CONFLICTS_CONFIRMED = "ROOM_CAPACITY_CONFLICTS_CONFIRMED"
    ROOM_IN_USE = "ROOM_IN_USE"
    CALL_SCHEDULING_LOCKED = "CALL_SCHEDULING_LOCKED"
    COMMITTEE_REPLACEMENT_REQUIRES_POST_SCHEDULING = (
        "COMMITTEE_REPLACEMENT_REQUIRES_POST_SCHEDULING"
    )
    ACTIVE_TERM_ENROLMENT_EXISTS = "ACTIVE_TERM_ENROLMENT_EXISTS"
    ACTIVE_TERM_ENROLMENT_REQUIRED = "ACTIVE_TERM_ENROLMENT_REQUIRED"
    TERM_ENROLMENT_CORRECTION_BLOCKED = "TERM_ENROLMENT_CORRECTION_BLOCKED"
    TERM_ENROLMENT_REPLACEMENT_CONFLICT = "TERM_ENROLMENT_REPLACEMENT_CONFLICT"
    APPROVAL_DEADLINE_PASSED = "APPROVAL_DEADLINE_PASSED"
    ATTEMPT_TRANSITION_INVALID = "ATTEMPT_TRANSITION_INVALID"
    EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS = "EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS"
    ATTEMPT_CLOSED = "ATTEMPT_CLOSED"
    STALE_ATTEMPT = "STALE_ATTEMPT"
    SUBMISSION_LOCKED = "SUBMISSION_LOCKED"
    SUBMISSION_DEADLINE_PASSED = "SUBMISSION_DEADLINE_PASSED"
    ATTEMPT_NOT_SUBMITTABLE = "ATTEMPT_NOT_SUBMITTABLE"
    IDEMPOTENCY_KEY_CONFLICT = "IDEMPOTENCY_KEY_CONFLICT"
    SUBMISSION_FILE_TOO_LARGE = "SUBMISSION_FILE_TOO_LARGE"
    SUBMISSION_FILE_TYPE_NOT_ALLOWED = "SUBMISSION_FILE_TYPE_NOT_ALLOWED"
    SUBMISSION_VALIDATION_FAILED = "SUBMISSION_VALIDATION_FAILED"
    SUBMISSION_FILE_INTEGRITY_ERROR = "SUBMISSION_FILE_INTEGRITY_ERROR"
    SUBMISSION_STORAGE_UNAVAILABLE = "SUBMISSION_STORAGE_UNAVAILABLE"
    SUBMISSION_REVIEW_INCOMPLETE = "SUBMISSION_REVIEW_INCOMPLETE"
    EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE = "EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE"
    PRIVATE_NOTICE_EXISTS = "PRIVATE_NOTICE_EXISTS"
    NO_ACTIVE_EVALUATION_SCHEME = "NO_ACTIVE_EVALUATION_SCHEME"
    EVALUATION_SCHEME_NOT_EDITABLE = "EVALUATION_SCHEME_NOT_EDITABLE"
    EVALUATION_SCHEME_INCOMPLETE = "EVALUATION_SCHEME_INCOMPLETE"
    SUBMISSION_VERSION_NOT_ACTIVE = "SUBMISSION_VERSION_NOT_ACTIVE"
    REVIEW_RECORD_ALREADY_EXISTS = "REVIEW_RECORD_ALREADY_EXISTS"
    SUBMISSION_DOSSIER_NOT_AVAILABLE = "SUBMISSION_DOSSIER_NOT_AVAILABLE"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class ProblemFieldError(BaseModel):
    """A field-level validation or domain error."""

    field: str
    message: str


class ProblemDetail(BaseModel):
    """RFC 9457 problem details with TFEMngr extensions."""

    type: str = Field(examples=["urn:tfemngr:problem:not-found"])
    title: str = Field(examples=["Not Found"])
    status: int = Field(examples=[404])
    detail: str = Field(examples=["The requested resource does not exist."])
    instance: str = Field(examples=["/api/v1/unknown"])
    code: ErrorCode = Field(examples=[ErrorCode.NOT_FOUND])
    trace_id: str = Field(examples=["0192f0c4-2f2a-7c3a-9e5e-4b5f2c8f0f31"])
    errors: list[ProblemFieldError] = Field(default_factory=list)


PROBLEM_COMPONENT_NAME = "ProblemDetail"
PROBLEM_SCHEMA: dict[str, Any] = {
    "$ref": f"#/components/schemas/{PROBLEM_COMPONENT_NAME}",
}


def problem_openapi_components() -> dict[str, dict[str, Any]]:
    """Return the reusable OpenAPI components referenced by problem responses."""

    schema = ProblemDetail.model_json_schema(ref_template="#/components/schemas/{model}")
    definitions: dict[str, dict[str, Any]] = schema.pop("$defs", {})
    schema["title"] = PROBLEM_COMPONENT_NAME
    components = {PROBLEM_COMPONENT_NAME: schema}
    components.update(definitions)
    return components


def install_problem_openapi_components(app: FastAPI) -> None:
    """Register the shared problem components in the application OpenAPI schema."""

    base_openapi = app.openapi

    def openapi_with_problem_components() -> dict[str, Any]:
        schema = base_openapi()
        components = schema.setdefault("components", {}).setdefault("schemas", {})
        components.update(problem_openapi_components())
        return schema

    app.openapi = openapi_with_problem_components  # type: ignore[method-assign]


PROBLEM_RESPONSE = {
    "description": "RFC 9457 problem details",
    "content": {
        PROBLEM_CONTENT_TYPE: {
            "schema": PROBLEM_SCHEMA,
        }
    },
}

COMMON_ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    400: PROBLEM_RESPONSE,
    401: PROBLEM_RESPONSE,
    403: PROBLEM_RESPONSE,
    404: PROBLEM_RESPONSE,
    409: PROBLEM_RESPONSE,
    422: PROBLEM_RESPONSE,
    429: PROBLEM_RESPONSE,
    500: PROBLEM_RESPONSE,
}

_HTTP_ERROR_CODES = {
    400: ErrorCode.VALIDATION_ERROR,
    401: ErrorCode.NOT_AUTHENTICATED,
    403: ErrorCode.NOT_AUTHORIZED,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.METHOD_NOT_ALLOWED,
    409: ErrorCode.CONFLICT,
    422: ErrorCode.VALIDATION_ERROR,
    429: ErrorCode.RATE_LIMITED,
}


class ProblemException(Exception):
    """Raise a deliberate API problem without leaking implementation details."""

    def __init__(
        self,
        *,
        status_code: int,
        code: ErrorCode,
        detail: str,
        title: str | None = None,
        errors: list[ProblemFieldError] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.title = title or _title_for(status_code)
        self.errors = errors or []
        self.headers = headers


def _title_for(status_code: int) -> str:
    try:
        return HTTPStatus(status_code).phrase
    except ValueError:
        return "Request failed"


def _type_for(code: ErrorCode) -> str:
    return f"urn:tfemngr:problem:{code.value.lower().replace('_', '-')}"


def problem_response(
    request: Request,
    *,
    status_code: int,
    code: ErrorCode,
    detail: str,
    title: str | None = None,
    errors: list[ProblemFieldError] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """Build a problem response and record the code for the access log."""

    request.state.error_code = code.value
    body = ProblemDetail(
        type=_type_for(code),
        title=title or _title_for(status_code),
        status=status_code,
        detail=detail,
        instance=request.url.path,
        code=code,
        trace_id=get_request_id() or "unknown",
        errors=errors or [],
    )
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(mode="json"),
        media_type=PROBLEM_CONTENT_TYPE,
        headers=headers,
    )


def install_exception_handlers(app: FastAPI) -> None:
    """Register the single problem-response policy for the API."""

    @app.exception_handler(ProblemException)
    async def handle_problem_exception(request: Request, exc: ProblemException) -> JSONResponse:
        return problem_response(
            request,
            status_code=exc.status_code,
            code=exc.code,
            detail=exc.detail,
            title=exc.title,
            errors=exc.errors,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        field_errors = [
            ProblemFieldError(
                field=".".join(str(part) for part in error.get("loc", ("body",))),
                message=str(error.get("msg", "Invalid value")),
            )
            for error in exc.errors()
        ]
        return problem_response(
            request,
            status_code=422,
            code=ErrorCode.VALIDATION_ERROR,
            title="Request validation failed",
            detail="One or more request fields are invalid.",
            errors=field_errors,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else _title_for(exc.status_code)
        return problem_response(
            request,
            status_code=exc.status_code,
            code=_HTTP_ERROR_CODES.get(exc.status_code, ErrorCode.INTERNAL_ERROR),
            detail=detail,
            headers=exc.headers,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled application error", exc_info=exc)
        return problem_response(
            request,
            status_code=500,
            code=ErrorCode.INTERNAL_ERROR,
            detail="An unexpected error occurred. Use the trace ID when contacting support.",
        )


def problem_document(status_code: int, description: str) -> dict[str, Any]:
    """Return an OpenAPI response entry for a documented problem status."""

    return {
        "description": description,
        "content": {PROBLEM_CONTENT_TYPE: {"schema": PROBLEM_SCHEMA}},
    }
