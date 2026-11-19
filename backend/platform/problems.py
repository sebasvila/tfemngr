"""Shared constructors for deliberate API problem responses."""

from __future__ import annotations

from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError

_DEFAULT_FORBIDDEN = "You do not have permission to perform this action."
_DEFAULT_NOT_FOUND = "The requested resource does not exist."
_DEFAULT_STALE = "This record changed since it was loaded. Refresh and try again."


def forbidden(detail: str = _DEFAULT_FORBIDDEN) -> ProblemException:
    return ProblemException(
        status_code=403,
        code=ErrorCode.NOT_AUTHORIZED,
        detail=detail,
    )


def not_found(detail: str = _DEFAULT_NOT_FOUND) -> ProblemException:
    return ProblemException(
        status_code=404,
        code=ErrorCode.NOT_FOUND,
        detail=detail,
    )


def conflict(detail: str) -> ProblemException:
    return ProblemException(
        status_code=409,
        code=ErrorCode.CONFLICT,
        detail=detail,
    )


def stale(detail: str = _DEFAULT_STALE) -> ProblemException:
    return ProblemException(
        status_code=409,
        code=ErrorCode.STALE_VERSION,
        detail=detail,
    )


def problem(status_code: int, code: ErrorCode, detail: str) -> ProblemException:
    """Build a deliberate problem response with a specific error code."""

    return ProblemException(status_code=status_code, code=code, detail=detail)


def validation(
    field: str,
    message: str,
    *,
    detail: str | None = None,
) -> ProblemException:
    return ProblemException(
        status_code=422,
        code=ErrorCode.VALIDATION_ERROR,
        detail=detail or message,
        errors=[ProblemFieldError(field=field, message=message)],
    )
