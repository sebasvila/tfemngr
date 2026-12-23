"""Worker claim, lease, heartbeat, and retry boundary for scheduling runs."""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from threading import Event, Thread

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.registrar.models import RegistrarTask
from backend.modules.registrar.service import create_task_item_in_transaction
from backend.modules.scheduling.execution import (
    LeaseLostError,
    SchedulingExecutionResult,
    SchedulingExecutor,
    StaleSnapshotError,
)
from backend.modules.scheduling.models import SchedulingRun
from backend.modules.scheduling.planner import SchedulingPlannerError
from backend.modules.scheduling.policy import (
    DEFAULT_SOLVER_TIME_LIMIT_SECONDS,
    SCHEDULING_LEASE_GRACE_SECONDS,
)
from backend.platform.db import Database
from backend.shared.domain import (
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    SchedulingRunStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import PAGE_MAX_CHARS
from backend.shared.time import utc_now

logger = logging.getLogger(__name__)

_TASK_FAILURE_CODES = frozenset({"SNAPSHOT_STALE", "LEASE_EXPIRED", "EXECUTION_ERROR"})
_SQLITE_SCHEDULING_LOCK = threading.Lock()
_ADVISORY_LOCK_KEY = 0x5446454D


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


def _failure_task(
    session: Session,
    run: SchedulingRun,
    *,
    error_code: str,
    error_message: str,
) -> None:
    task = RegistrarTask(
        task_type=RegistrarTaskType.RECONCILIATION.value,
        status=RegistrarTaskStatus.PENDING.value,
        dedupe_key=f"scheduling-run:{run.id}",
        notes="Scheduling run needs clerk reconciliation.",
    )
    session.add(task)
    session.flush()
    create_task_item_in_transaction(
        session,
        task,
        item_type=RegistrarTaskItemType.RECONCILIATION,
        external_reference=f"scheduling-run:{run.id}:failure",
        term_id=run.term_id,
        call_id=run.call_id,
        error_code=error_code,
        error_message=error_message,
        actor_user_id=None,
        request_id=None,
        ip_address=None,
    )
    record_audit(
        session,
        action="scheduling.diagnostics.created",
        entity_type="scheduling_run",
        entity_id=run.id,
        after={"task_id": task.id, "error_code": error_code},
    )


class SchedulingWorker:
    """Claim pending runs, recover expired leases, and record retry outcomes."""

    def __init__(
        self,
        database: Database,
        *,
        worker_id: str | None = None,
        clock: Callable[[], datetime] = utc_now,
        executor: SchedulingExecutor | None = None,
        timezone: str = "Europe/Andorra",
    ) -> None:
        self.database = database
        self.worker_id = worker_id or f"scheduler-{new_uuid7_str()}"
        self.clock = clock
        self.executor = executor or SchedulingExecutor(database, timezone=timezone)

    def _run_with_heartbeat(
        self,
        run_id: str,
        *,
        on_progress: Callable[[], None] | None,
        now: datetime | None,
    ) -> SchedulingExecutionResult:
        stop = Event()

        def beat() -> None:
            while not stop.wait(10):
                if on_progress is not None:
                    on_progress()

        thread = Thread(target=beat, daemon=True) if on_progress is not None else None
        if thread is not None:
            thread.start()
        try:
            return self.executor.execute(run_id, worker_id=self.worker_id, now=now)
        finally:
            stop.set()
            if thread is not None:
                thread.join(timeout=5)

    @contextmanager
    def _execution_lock(self) -> Iterator[bool]:
        if self.database.write_engine.dialect.name == "sqlite":
            acquired = _SQLITE_SCHEDULING_LOCK.acquire(blocking=False)
            try:
                yield acquired
            finally:
                if acquired:
                    _SQLITE_SCHEDULING_LOCK.release()
            return
        with self.database.write_engine.connect() as connection:
            acquired = bool(
                connection.execute(
                    text("SELECT pg_try_advisory_lock(:key)"),
                    {"key": _ADVISORY_LOCK_KEY},
                ).scalar()
            )
            try:
                yield acquired
            finally:
                if acquired:
                    connection.execute(
                        text("SELECT pg_advisory_unlock(:key)"),
                        {"key": _ADVISORY_LOCK_KEY},
                    )

    def process_next(
        self,
        *,
        on_progress: Callable[[], None] | None = None,
        now: datetime | None = None,
    ) -> SchedulingExecutionResult | None:
        """Recover expired leases, claim one run, and execute it."""

        with self._execution_lock() as acquired:
            if not acquired:
                return None
            return self._process_next_locked(on_progress=on_progress, now=now)

    def _process_next_locked(
        self,
        *,
        on_progress: Callable[[], None] | None,
        now: datetime | None,
    ) -> SchedulingExecutionResult | None:
        self.recover_expired(now=now)
        claimed = self.claim_next(now=now)
        if claimed is None:
            return None
        try:
            return self._run_with_heartbeat(
                claimed.id,
                on_progress=on_progress,
                now=now,
            )
        except StaleSnapshotError:
            self.record_failure(
                claimed.id,
                error_code="SNAPSHOT_STALE",
                error_message="The scheduling inputs changed before commit.",
                retryable=True,
                now=now,
            )
            return None
        except LeaseLostError:
            logger.warning(
                "scheduling lease lost before completion",
                extra={"run_id": claimed.id},
            )
            return None
        except SchedulingPlannerError as exc:
            self.record_failure(
                claimed.id,
                error_code=exc.code,
                error_message=exc.message,
                retryable=False,
                now=now,
            )
            logger.exception(
                "scheduling planner failed",
                extra={"run_id": claimed.id, "error_code": exc.code},
            )
            return None
        except Exception as exc:
            self.record_failure(
                claimed.id,
                error_code="EXECUTION_ERROR",
                error_message=f"{type(exc).__name__}: {exc}",
                retryable=True,
                now=now,
            )
            logger.exception(
                "scheduling execution failed",
                extra={"run_id": claimed.id},
            )
            return None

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
                    _failure_task(
                        session,
                        run,
                        error_code="LEASE_EXPIRED",
                        error_message=run.error_message or "",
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
            run.error_message = error_message[:PAGE_MAX_CHARS]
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
                if error_code in _TASK_FAILURE_CODES:
                    _failure_task(
                        session,
                        run,
                        error_code=error_code,
                        error_message=error_message,
                    )
            run.updated_at = current
            session.flush()
            return True
