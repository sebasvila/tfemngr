"""Prometheus-compatible operational metrics for the Phase 0 service."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, select
from sqlalchemy.engine import make_url

from backend import __version__
from backend.api.deps import get_app_settings, get_database
from backend.modules.notifications.models import OutboxEvent, OutboxStatus
from backend.modules.submissions.cleanup import (
    budget_for_kind,
    capacity_warnings,
    storage_usage,
)
from backend.platform.metrics import MetricsRegistry
from backend.platform.schema import inspect_schema
from backend.platform.worker_metrics import (
    WORKER_TASK_METRICS_FILENAME,
    read_worker_task_metrics,
)
from backend.shared.domain import SubmissionFileKind
from backend.shared.time import utc_now

router = APIRouter(tags=["observability"])


def _label(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _disk_lines(database_url: str) -> list[str]:
    database_path = make_url(database_url).database
    if not database_path or database_path == ":memory:":
        directory = Path("/data") if Path("/data").exists() else Path.cwd()
    else:
        directory = Path(database_path).expanduser().resolve().parent
    try:
        usage = shutil.disk_usage(directory)
    except OSError:
        return [
            "# HELP tfemngr_disk_free_bytes Free bytes on the data filesystem.",
            "# TYPE tfemngr_disk_free_bytes gauge",
            f'tfemngr_disk_free_bytes{{path="{_label(str(directory))}"}} 0',
        ]
    return [
        "# HELP tfemngr_disk_free_bytes Free bytes on the data filesystem.",
        "# TYPE tfemngr_disk_free_bytes gauge",
        f'tfemngr_disk_free_bytes{{path="{_label(str(directory))}"}} {usage.free}',
        "# HELP tfemngr_disk_total_bytes Total bytes on the data filesystem.",
        "# TYPE tfemngr_disk_total_bytes gauge",
        f'tfemngr_disk_total_bytes{{path="{_label(str(directory))}"}} {usage.total}',
    ]


def _heartbeat_lines(name: str, runtime_directory: str) -> list[str]:
    path = Path(runtime_directory) / f"{name}-heartbeat"
    lines = [
        f"# HELP tfemngr_{name}_heartbeat_age_seconds Seconds since {name} last heartbeat.",
        f"# TYPE tfemngr_{name}_heartbeat_age_seconds gauge",
    ]
    try:
        age = max(0.0, time.time() - path.stat().st_mtime)
    except OSError:
        lines.append(f"tfemngr_{name}_heartbeat_age_seconds -1")
    else:
        lines.append(f"tfemngr_{name}_heartbeat_age_seconds {age:.3f}")
    return lines


def _worker_task_lines(runtime_directory: str) -> list[str]:
    metrics = read_worker_task_metrics(Path(runtime_directory) / WORKER_TASK_METRICS_FILENAME)
    if not metrics:
        return []
    lines = [
        "# HELP tfemngr_worker_task_duration_seconds Last duration of a worker maintenance task.",
        "# TYPE tfemngr_worker_task_duration_seconds gauge",
        "# HELP tfemngr_worker_task_completed_timestamp_seconds "
        "Last completion time of a worker task.",
        "# TYPE tfemngr_worker_task_completed_timestamp_seconds gauge",
        "# HELP tfemngr_worker_task_failures_total Worker maintenance task failures.",
        "# TYPE tfemngr_worker_task_failures_total counter",
    ]
    for task, metric in sorted(metrics.items()):
        label = _label(task)
        lines.append(
            f'tfemngr_worker_task_duration_seconds{{task="{label}"}} {metric.duration_seconds:.6f}'
        )
        lines.append(
            f'tfemngr_worker_task_completed_timestamp_seconds{{task="{label}"}} '
            f"{metric.completed_at:.3f}"
        )
        lines.append(f'tfemngr_worker_task_failures_total{{task="{label}"}} {metric.failures}')
    return lines


@router.get(
    "/metrics",
    response_class=PlainTextResponse,
    summary="Operational metrics",
    include_in_schema=False,
)
def metrics(request: Request) -> PlainTextResponse:
    """Return Prometheus text metrics for database, outbox, disk, heartbeats, and tasks."""

    settings = get_app_settings(request)
    database = get_database(request)
    registry: MetricsRegistry = request.app.state.metrics

    database_up = 1
    schema_current = 0
    outbox_counts: dict[str, int] = {status.value: 0 for status in OutboxStatus}
    oldest_pending_age = -1.0
    usage: dict[str, int] = {kind.value: 0 for kind in SubmissionFileKind}
    try:
        database.ping()
        schema = inspect_schema(database)
        schema_current = 1 if schema.is_current else 0
        with database.read_session() as session:
            rows = session.execute(
                select(OutboxEvent.status, func.count()).group_by(OutboxEvent.status)
            ).all()
            for status, count in rows:
                outbox_counts[str(status)] = int(count)
            oldest = session.scalar(
                select(func.min(OutboxEvent.created_at)).where(
                    OutboxEvent.status.in_([OutboxStatus.PENDING.value, OutboxStatus.CLAIMED.value])
                )
            )
            if oldest is not None:
                oldest_pending_age = max(0.0, (utc_now() - oldest).total_seconds())
            usage = storage_usage(session)
    except Exception:
        database_up = 0

    lines = [
        "# HELP tfemngr_info Build identity.",
        "# TYPE tfemngr_info gauge",
        (
            f'tfemngr_info{{version="{_label(__version__)}",'
            f'environment="{_label(settings.environment)}"}} 1'
        ),
        "# HELP tfemngr_database_up Whether the database answers a trivial query.",
        "# TYPE tfemngr_database_up gauge",
        f"tfemngr_database_up {database_up}",
        "# HELP tfemngr_schema_current Whether the database is at the packaged schema head.",
        "# TYPE tfemngr_schema_current gauge",
        f"tfemngr_schema_current {schema_current}",
        "# HELP tfemngr_outbox_events Outbox events by lifecycle status.",
        "# TYPE tfemngr_outbox_events gauge",
    ]
    for status, count in sorted(outbox_counts.items()):
        lines.append(f'tfemngr_outbox_events{{status="{status}"}} {count}')
    lines.extend(
        [
            "# HELP tfemngr_outbox_oldest_pending_age_seconds Age of the oldest queued event.",
            "# TYPE tfemngr_outbox_oldest_pending_age_seconds gauge",
            f"tfemngr_outbox_oldest_pending_age_seconds {oldest_pending_age:.3f}",
        ]
    )
    warnings = capacity_warnings(settings, usage)
    lines.extend(
        [
            "# HELP tfemngr_submission_storage_bytes Retained logical submission bytes by kind.",
            "# TYPE tfemngr_submission_storage_bytes gauge",
            "# HELP tfemngr_submission_storage_budget_bytes "
            "Advisory submission storage budget by kind.",
            "# TYPE tfemngr_submission_storage_budget_bytes gauge",
            "# HELP tfemngr_submission_storage_warning Whether a kind is at the warning threshold.",
            "# TYPE tfemngr_submission_storage_warning gauge",
        ]
    )
    for kind in SubmissionFileKind:
        lines.append(
            f'tfemngr_submission_storage_bytes{{kind="{_label(kind.value)}"}} '
            f"{usage.get(kind.value, 0)}"
        )
        lines.append(
            f'tfemngr_submission_storage_budget_bytes{{kind="{_label(kind.value)}"}} '
            f"{budget_for_kind(settings, kind)}"
        )
        lines.append(
            f'tfemngr_submission_storage_warning{{kind="{_label(kind.value)}"}} '
            f"{1 if warnings.get(kind.value) else 0}"
        )
    lines.extend(_disk_lines(settings.database_url))
    lines.extend(_heartbeat_lines("worker", settings.runtime_dir))
    lines.extend(_heartbeat_lines("backup", settings.runtime_dir))
    lines.extend(_worker_task_lines(settings.runtime_dir))
    lines.extend(registry.render())
    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/plain; version=0.0.4")
