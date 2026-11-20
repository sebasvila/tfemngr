"""Worker claim, lease, and retry boundary for scheduling runs.

The solver executor is added in the next P2.6 slice. This module keeps the
claim and failure transitions in one place so the executor can run outside a
database transaction and return a terminal or retryable outcome safely.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select

from backend.modules.audit.service import record_audit
from backend.modules.scheduling.models import SchedulingRun
from backend.modules.scheduling.policy import (
    DEFAULT_SOLVER_TIME_LIMIT_SECONDS,
    SCHEDULING_LEASE_GRACE_SECONDS,
)
from backend.platform.db import Database
from backend.shared.domain import SchedulingRunStatus
from backend.shared.ids import new_uuid7_str
from backend.shared.time import utc_now


@dataclass(frozen=True)
class ClaimedSchedulingRun:
    """The run fields a worker needs to execute outside the claim transaction."""

    id: str
    call_id: str
    term_id: str
    scope: str
    trigger: str
    targets_json: str
    parameters_json: str
    attempts: int
    max_attempts: int
    lease_expires_at: datetime


def _json_dict(value: str) -> dict[str, object]:
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _lease_seconds(parameters_json: str) -> int:
    value = _json_dict(parameters_json).get("solver_time_limit_seconds")
    time_limit = (
        value if isinstance(value, int) and value >= 1 else DEFAULT_SOLVER_TIME_LIMIT_SECONDS
    )
    return time_limit + SCHEDULING_LEASE_GRACE_SECONDS


class SchedulingWorker:
    """Claim pending runs, recover expired leases, and record retry outcomes."""

    def __init__(
        self,
        database: Database,
        *,
        worker_id: str | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self.database = database
        self.worker_id = worker_id or f"scheduler-{new_uuid7_str()}"
        self.clock = clock

    def recover_expired(self, *, now: datetime | None = None) -> int:
        """Return expired leases to the queue or fail them after max attempts."""

        current = now or self.clock()
        recovered = 0
        with self.database.write_session() as session:
            rows = list(
                session.scalars(
                    select(SchedulingRun)
                    .where(
                        SchedulingRun.status == SchedulingRunStatus.RUNNING.value,
                        SchedulingRun.lease_expires_at.is_not(None),
                        SchedulingRun.lease_expires_at <= current,
                    )
                    .order_by(SchedulingRun.created_at, SchedulingRun.id)
                ).all()
            )
            for run in rows:
                run.attempts += 1
                run.claimed_by = None
                run.lease_expires_at = None
                run.available_at = current
                if run.attempts >= run.max_attempts:
                    run.status = SchedulingRunStatus.FAILED.value
                    run.error_code = "LEASE_EXPIRED"
                    run.error_message = "The worker lease expired after the maximum attempts."
                    run.completed_at = current
                    record_audit(
                        session,
                        action="scheduling.run.failed",
                        entity_type="scheduling_run",
                        entity_id=run.id,
                        after={
                            "status": run.status,
                            "error_code": run.error_code,
                            "attempts": run.attempts,
                        },
                    )
                else:
                    run.status = SchedulingRunStatus.PENDING.value
                    run.error_code = None
                    run.error_message = None
                recovered += 1
            session.flush()
        return recovered

    def claim_next(self, *, now: datetime | None = None) -> ClaimedSchedulingRun | None:
        """Claim the oldest due pending run and lease it to this worker."""

        current = now or self.clock()
        statement = (
            select(SchedulingRun)
            .where(
                SchedulingRun.status == SchedulingRunStatus.PENDING.value,
                SchedulingRun.available_at <= current,
            )
            .order_by(SchedulingRun.available_at, SchedulingRun.created_at, SchedulingRun.id)
            .limit(1)
        )
        if self.database.write_engine.dialect.name != "sqlite":
            statement = statement.with_for_update(skip_locked=True)

        with self.database.write_session() as session:
            run = session.scalar(statement)
            if run is None:
                return None
            run.status = SchedulingRunStatus.RUNNING.value
            run.claimed_by = self.worker_id
            run.error_code = None
            run.error_message = None
            if run.started_at is None:
                run.started_at = current
            run.lease_expires_at = current + timedelta(seconds=_lease_seconds(run.parameters_json))
            run.updated_at = current
            record_audit(
                session,
                action="scheduling.run.claimed",
                entity_type="scheduling_run",
                entity_id=run.id,
                after={
                    "worker_id": self.worker_id,
                    "attempts": run.attempts,
                    "lease_expires_at": run.lease_expires_at.isoformat(),
                },
            )
            session.flush()
            return ClaimedSchedulingRun(
                id=run.id,
                call_id=run.call_id,
                term_id=run.term_id,
                scope=run.scope,
                trigger=run.trigger,
                targets_json=run.targets_json,
                parameters_json=run.parameters_json,
                attempts=run.attempts,
                max_attempts=run.max_attempts,
                lease_expires_at=run.lease_expires_at,
            )

    def release_for_shutdown(
        self,
        run_id: str,
        *,
        now: datetime | None = None,
    ) -> bool:
        """Return a running lease to the queue without counting a failure."""

        current = now or self.clock()
        with self.database.write_session() as session:
            run = session.get(SchedulingRun, run_id)
            if (
                run is None
                or run.status != SchedulingRunStatus.RUNNING.value
                or run.claimed_by != self.worker_id
            ):
                return False
            run.status = SchedulingRunStatus.PENDING.value
            run.claimed_by = None
            run.lease_expires_at = None
            run.available_at = current
            run.updated_at = current
            session.flush()
            return True

    def record_failure(
        self,
        run_id: str,
        *,
        error_code: str,
        error_message: str,
        retryable: bool,
        now: datetime | None = None,
    ) -> bool:
        """Record a failed execution, retrying until the attempt limit is reached."""

        current = now or self.clock()
        with self.database.write_session() as session:
            run = session.get(SchedulingRun, run_id)
            if (
                run is None
                or run.status != SchedulingRunStatus.RUNNING.value
                or run.claimed_by != self.worker_id
            ):
                return False
            run.claimed_by = None
            run.lease_expires_at = None
            run.error_code = error_code
            run.error_message = error_message[:2000]
            run.available_at = current
            run.attempts += 1
            retry = retryable and run.attempts < run.max_attempts
            if retry:
                run.status = SchedulingRunStatus.PENDING.value
                run.error_code = None
                run.error_message = None
            else:
                run.status = SchedulingRunStatus.FAILED.value
                run.completed_at = current
                record_audit(
                    session,
                    action="scheduling.run.failed",
                    entity_type="scheduling_run",
                    entity_id=run.id,
                    after={
                        "status": run.status,
                        "error_code": error_code,
                        "attempts": run.attempts,
                    },
                )
            run.updated_at = current
            session.flush()
            return True
