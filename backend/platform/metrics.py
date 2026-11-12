"""Small in-process metrics registry for the Phase 0 operational endpoint."""

from __future__ import annotations

import threading
from collections import defaultdict

_DURATION_BUCKETS = (
    0.005,
    0.01,
    0.025,
    0.05,
    0.1,
    0.25,
    0.5,
    1.0,
    2.5,
    5.0,
    10.0,
)


class MetricsRegistry:
    """Thread-safe request counters shared by the API process."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[tuple[str, int], int] = defaultdict(int)
        self._duration_buckets: dict[tuple[str, int], dict[float, int]] = defaultdict(
            lambda: dict.fromkeys(_DURATION_BUCKETS, 0)
        )
        self._duration_sum: dict[tuple[str, int], float] = defaultdict(float)
        self._duration_count: dict[tuple[str, int], int] = defaultdict(int)
        self._in_progress = 0

    def request_started(self) -> None:
        with self._lock:
            self._in_progress += 1

    def request_finished(
        self,
        *,
        method: str,
        status: int,
        duration_seconds: float,
    ) -> None:
        duration = max(0.0, duration_seconds)
        key = (method, status)
        with self._lock:
            self._in_progress = max(0, self._in_progress - 1)
            self._requests[key] += 1
            buckets = self._duration_buckets[key]
            for bucket in _DURATION_BUCKETS:
                if duration <= bucket:
                    buckets[bucket] += 1
            self._duration_sum[key] += duration
            self._duration_count[key] += 1

    def render(self) -> list[str]:
        with self._lock:
            in_progress = self._in_progress
            requests = sorted(self._requests.items())
            duration_buckets = {key: dict(values) for key, values in self._duration_buckets.items()}
            duration_sum = dict(self._duration_sum)
            duration_count = dict(self._duration_count)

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
        lines.extend(
            [
                "# HELP tfemngr_http_request_duration_seconds API request latency.",
                "# TYPE tfemngr_http_request_duration_seconds histogram",
            ]
        )
        for (method, status), buckets in sorted(duration_buckets.items()):
            for bucket in _DURATION_BUCKETS:
                lines.append(
                    "tfemngr_http_request_duration_seconds_bucket"
                    f'{{method="{method}",status="{status}",le="{bucket}"}} '
                    f"{buckets[bucket]}"
                )
            lines.append(
                "tfemngr_http_request_duration_seconds_bucket"
                f'{{method="{method}",status="{status}",le="+Inf"}} '
                f"{duration_count[(method, status)]}"
            )
            lines.append(
                "tfemngr_http_request_duration_seconds_sum"
                f'{{method="{method}",status="{status}"}} '
                f"{duration_sum[(method, status)]:.6f}"
            )
            lines.append(
                "tfemngr_http_request_duration_seconds_count"
                f'{{method="{method}",status="{status}"}} '
                f"{duration_count[(method, status)]}"
            )
        return lines
