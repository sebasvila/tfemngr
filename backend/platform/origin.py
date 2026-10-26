"""Origin checks for unsafe browser requests."""

from __future__ import annotations

from urllib.parse import urlsplit

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

from backend.platform.errors import ErrorCode, problem_response

_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


class OriginCheckMiddleware(BaseHTTPMiddleware):
    """Reject unsafe browser requests from origins outside the CORS allow-list.

    Non-browser clients generally omit ``Origin`` and remain usable for CLI and
    server-to-server integrations. Browsers send ``Origin`` or a referrer for
    cross-origin form/fetch submissions; those requests must name an allowed
    origin.
    """

    def __init__(self, app: ASGIApp, *, allowed_origins: set[str]) -> None:
        super().__init__(app)
        self.allowed_origins = {origin.rstrip("/") for origin in allowed_origins}

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method.upper() in _UNSAFE_METHODS:
            origin = request.headers.get("origin")
            if origin is None:
                referer = request.headers.get("referer")
                if referer:
                    parsed = urlsplit(referer)
                    if parsed.scheme and parsed.netloc:
                        origin = f"{parsed.scheme}://{parsed.netloc}"
            if origin is not None and origin.rstrip("/") not in self.allowed_origins:
                return problem_response(
                    request,
                    status_code=403,
                    code=ErrorCode.CSRF_INVALID,
                    detail="The request origin is not allowed.",
                )
        return await call_next(request)
