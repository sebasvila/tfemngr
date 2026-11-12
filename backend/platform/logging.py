"""Request IDs, context propagation, and structured application logging."""

from __future__ import annotations

import json
import logging
import re
import time
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from backend.shared.ids import new_uuid7_str

REQUEST_ID_HEADER = "X-Request-ID"
_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)

access_logger = logging.getLogger("tfemngr.access")

_RESERVED_LOG_FIELDS = {
    "args",
    "asctime",
    "created",
    "exc_info",
    "exc_text",
    "filename",
    "funcName",
    "levelname",
    "levelno",
    "lineno",
    "module",
    "msecs",
    "message",
    "msg",
    "name",
    "pathname",
    "process",
    "processName",
    "relativeCreated",
    "stack_info",
    "taskName",
    "thread",
    "threadName",
}


class JsonFormatter(logging.Formatter):
    """Render one JSON object per log line with the active request ID."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
        }
        current_request_id = _request_id.get()
        if current_request_id:
            payload["request_id"] = current_request_id
        for key, value in record.__dict__.items():
            if key not in _RESERVED_LOG_FIELDS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: str) -> None:
    """Configure application logging once."""

    root = logging.getLogger()
    root.setLevel(level.upper())
    access_logger.disabled = False
    if root.handlers:
        for handler in root.handlers:
            handler.setFormatter(JsonFormatter())
        return
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)


def get_request_id() -> str | None:
    """Return the request ID bound to the current context, if any."""

    return _request_id.get()


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Accept a safe caller request ID or generate a UUIDv7 for the request."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        incoming = request.headers.get(REQUEST_ID_HEADER, "")
        request_id = incoming if _REQUEST_ID_PATTERN.fullmatch(incoming) else new_uuid7_str()
        token = _request_id.set(request_id)
        request.state.request_id = request_id
        request.state.error_code = None
        request.state.actor_user_id = None
        registry = request.app.state.metrics
        registry.request_started()
        started = time.perf_counter()
        try:
            try:
                response = await call_next(request)
            except Exception:
                duration_seconds = time.perf_counter() - started
                access_logger.exception(
                    "request failed",
                    extra={
                        "method": request.method,
                        "route": request.url.path,
                        "status": 500,
                        "duration_ms": round(duration_seconds * 1000, 2),
                        "client_ip": request.client.host if request.client else None,
                        "actor_user_id": request.state.actor_user_id,
                    },
                )
                registry.request_finished(
                    method=request.method,
                    status=500,
                    duration_seconds=duration_seconds,
                )
                raise

            duration_seconds = time.perf_counter() - started
            duration_ms = round(duration_seconds * 1000, 2)
            response.headers[REQUEST_ID_HEADER] = request_id
            access_logger.info(
                "request completed",
                extra={
                    "method": request.method,
                    "route": request.url.path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                    "client_ip": request.client.host if request.client else None,
                    "error_code": request.state.error_code,
                    "actor_user_id": request.state.actor_user_id,
                },
            )
            registry.request_finished(
                method=request.method,
                status=response.status_code,
                duration_seconds=duration_seconds,
            )
            return response
        finally:
            _request_id.reset(token)
