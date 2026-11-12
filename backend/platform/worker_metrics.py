"""File-backed worker task metrics shared with the API metrics endpoint."""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path

WORKER_TASK_METRICS_FILENAME = "worker-metrics.json"


@dataclass(frozen=True)
class WorkerTaskMetric:
    """Last observed duration, completion time and failure count for one task."""

    duration_seconds: float
    completed_at: float
    failures: int


def read_worker_task_metrics(path: Path) -> dict[str, WorkerTaskMetric]:
    """Read worker task metrics, returning an empty map for missing or bad data."""

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    tasks = payload.get("tasks") if isinstance(payload, dict) else None
    if not isinstance(tasks, dict):
        return {}
    parsed: dict[str, WorkerTaskMetric] = {}
    for name, value in tasks.items():
        if not isinstance(name, str) or not isinstance(value, dict):
            continue
        try:
            duration = max(0.0, float(value["duration_seconds"]))
            completed_at = float(value["completed_at"])
            failures = max(0, int(value["failures"]))
        except (KeyError, TypeError, ValueError):
            continue
        parsed[name] = WorkerTaskMetric(
            duration_seconds=duration,
            completed_at=completed_at,
            failures=failures,
        )
    return parsed


class WorkerTaskMetrics:
    """Record maintenance task timings for the shared operational endpoint."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()

    def record(self, task: str, duration_seconds: float, *, failed: bool) -> None:
        completed_at = time.time()
        with self._lock:
            metrics = read_worker_task_metrics(self._path)
            previous = metrics.get(task)
            metrics[task] = WorkerTaskMetric(
                duration_seconds=max(0.0, duration_seconds),
                completed_at=completed_at,
                failures=(previous.failures if previous is not None else 0) + (1 if failed else 0),
            )
            self._write(metrics)

    def _write(self, metrics: dict[str, WorkerTaskMetric]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "tasks": {
                task: {
                    "duration_seconds": metric.duration_seconds,
                    "completed_at": metric.completed_at,
                    "failures": metric.failures,
                }
                for task, metric in metrics.items()
            }
        }
        temporary = self._path.with_name(f".{self._path.name}.{os.getpid()}.tmp")
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        temporary.replace(self._path)
