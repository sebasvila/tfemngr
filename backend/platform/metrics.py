"""Small in-process metrics registry for the Phase 0 operational endpoint."""

from __future__ import annotations

import threading
from collections import defaultdict


class MetricsRegistry:
    """Thread-safe request counters shared by the API process."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[tuple[str, int], int] = defaultdict(int)
        self._in_progress = 0

    def request_started(self) -> None:
        with self._lock:
            self._in_progress += 1

    def request_finished(self, *, method: str, status: int) -> None:
        with self._lock:
            self._in_progress = max(0, self._in_progress - 1)
            self._requests[(method, status)] += 1

    def render(self) -> list[str]:
        with self._lock:
            in_progress = self._in_progress
            requests = sorted(self._requests.items())

        lines = [
            "# HELP tfemngr_http_requests_in_progress Current API requests.",
            "# TYPE tfemngr_http_requests_in_progress gauge",
            f"tfemngr_http_requests_in_progress {in_progress}",
            "# HELP tfemngr_http_requests_total Completed API requests.",
            "# TYPE tfemngr_http_requests_total counter",
        ]
        if not requests:
            lines.append('tfemngr_http_requests_total{method="none",status="0"} 0')
        else:
            for (method, status), count in requests:
                lines.append(
                    f'tfemngr_http_requests_total{{method="{method}",status="{status}"}} {count}'
                )
        return lines
