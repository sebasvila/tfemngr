"""Development-only per-request SQL statement counting for baseline diagnostics."""

from __future__ import annotations

from typing import Any

from sqlalchemy import event
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from backend.platform.db import Database

REQUEST_HEADER = "X-TFEM-Query-Count"
RESPONSE_HEADER = "X-TFEM-Query-Count"


class QueryCountMiddleware(BaseHTTPMiddleware):
    """Optionally count SQL statements for one request in development/tests.

    The middleware is a no-op unless the caller sends
    ``X-TFEM-Query-Count: 1``. It is installed only in development and test
    environments, where the volume baseline records read-model query counts.
    """

    def __init__(self, app: Any, database: Database) -> None:
        super().__init__(app)
        self.database = database

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.headers.get(REQUEST_HEADER) != "1":
            return await call_next(request)
        engines: dict[int, Any] = {
            id(self.database.read_engine): self.database.read_engine,
            id(self.database.write_engine): self.database.write_engine,
        }
        count = 0

        def before_cursor_execute(*args: Any, **kwargs: Any) -> None:
            del args, kwargs
            nonlocal count
            count += 1

        for engine in engines.values():
            event.listen(engine, "before_cursor_execute", before_cursor_execute)
        try:
            response = await call_next(request)
        finally:
            for engine in engines.values():
                event.remove(engine, "before_cursor_execute", before_cursor_execute)
        response.headers[RESPONSE_HEADER] = str(count)
        return response
