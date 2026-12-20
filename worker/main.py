"""Background worker for durable outbox dispatch.

The process validates the schema, claims due events, performs email I/O
outside database transactions, records retries, and writes a heartbeat for the
container health check.
"""

from __future__ import annotations

import logging
import signal
import time
from collections.abc import Callable
from pathlib import Path
from threading import Event
from types import FrameType

from backend.config import Settings
from backend.config import settings as base_settings
from backend.modules.dossier.hooks import AttemptLifecycleNotifications
from backend.modules.enrolment.deadlines import EnrollmentDeadlineWorker
from backend.modules.identity.access import disable_expired_accounts
from backend.modules.identity.retention import prune_auth_retention
from backend.modules.notifications.dispatcher import DispatchSummary, OutboxDispatcher
from backend.modules.notifications.reminders import ReminderWorker
from backend.modules.scheduling.execution import SchedulingExecutor
from backend.modules.scheduling.planner import require_solver_available
from backend.modules.scheduling.worker import SchedulingWorker
from backend.modules.submissions.cleanup import prune_submission_storage
from backend.modules.topics.inactivity import expire_inactive_topics
from backend.platform.db import Database
from backend.platform.logging import configure_logging
from backend.platform.mail import EmailPort, build_email_port
from backend.platform.schema import require_current_schema
from backend.platform.worker_metrics import (
    WORKER_TASK_METRICS_FILENAME,
    WorkerTaskMetrics,
)

logger = logging.getLogger(__name__)

HEARTBEAT_PATH = Path(base_settings.runtime_dir) / "worker-heartbeat"


class Worker:
    """Run the outbox loop until a stop signal arrives."""

    def __init__(
        self,
        database: Database,
        *,
        heartbeat_path: Path = HEARTBEAT_PATH,
        metrics_path: Path | None = None,
        email_port: EmailPort | None = None,
        app_settings: Settings | None = None,
        clock: Callable[[], float] = time.monotonic,
        deadline_worker: EnrollmentDeadlineWorker | None = None,
        reminder_worker: ReminderWorker | None = None,
    ) -> None:
        self._database = database
        self._heartbeat_path = heartbeat_path
        self._settings = app_settings or base_settings
        self._email_port = email_port or build_email_port(self._settings)
        self._dispatcher = OutboxDispatcher(
            database,
            self._email_port,
            self._settings,
        )
        self._scheduler = SchedulingWorker(
            database,
            timezone=self._settings.timezone,
            executor=SchedulingExecutor(
                database,
                timezone=self._settings.timezone,
            ),
        )
        self._deadline_worker = deadline_worker or EnrollmentDeadlineWorker(
            database,
            batch_size=self._settings.deadline_batch_size,
            notifications=AttemptLifecycleNotifications(
                timezone=self._settings.timezone,
                max_attempts=self._settings.outbox_max_attempts,
            ),
        )
        self._reminders = reminder_worker or ReminderWorker(
            database,
            settings=self._settings,
        )
        self._clock = clock
        self._last_maintenance: float | None = None
        self._metrics = WorkerTaskMetrics(
            metrics_path or Path(self._settings.runtime_dir) / WORKER_TASK_METRICS_FILENAME
        )
        self._stop = Event()

    def request_stop(self) -> None:
        """Ask the loop to stop after the current iteration."""

        self._stop.set()

    def _touch_heartbeat(self) -> None:
        try:
            self._heartbeat_path.write_text(str(time.time()), encoding="utf-8")
        except OSError:
            logger.exception("worker heartbeat write failed")

    def _maintenance_due(self) -> bool:
        if self._last_maintenance is None:
            return True
        return (
            self._clock() - self._last_maintenance
            >= self._settings.worker_maintenance_interval_seconds
        )

    def _record_maintenance_metric(
        self,
        task: str,
        duration: float,
        *,
        failed: bool,
    ) -> None:
        try:
            self._metrics.record(task, duration, failed=failed)
        except Exception:
            logger.exception("worker task metric write failed", extra={"task": task})

    def _run_maintenance_task(
        self,
        task: str,
        action: Callable[[], int],
        message: str,
    ) -> bool:
        started = time.perf_counter()
        try:
            affected = action()
        except Exception:
            self._record_maintenance_metric(
                task,
                time.perf_counter() - started,
                failed=True,
            )
            logger.exception(
                "worker maintenance task failed; continuing",
                extra={"task": task},
            )
            return False
        duration = time.perf_counter() - started
        self._record_maintenance_metric(task, duration, failed=False)
        logger.info(
            "worker maintenance task completed",
            extra={
                "task": task,
                "affected": affected,
                "duration_ms": round(duration * 1000, 2),
            },
        )
        if affected:
            logger.info(message, extra={"count": affected})
        return True

    def run_maintenance(self) -> None:
        """Run account, topic, and storage maintenance as independent best-effort tasks."""

        self._run_maintenance_task(
            "expire_accounts",
            lambda: disable_expired_accounts(self._database),
            "expired account access disabled",
        )
        self._run_maintenance_task(
            "expire_topics",
            lambda: expire_inactive_topics(self._database),
            "inactive topics returned to draft",
        )
        self._run_maintenance_task(
            "prune_auth",
            lambda: (
                prune_auth_retention(
                    self._database,
                    session_retention_days=self._settings.session_retention_days,
                    token_retention_days=self._settings.token_retention_days,
                ).total
            ),
            "expired authentication records pruned",
        )
        self._run_maintenance_task(
            "prune_submission_storage",
            lambda: (
                prune_submission_storage(
                    self._database,
                    self._settings,
                ).total
            ),
            "expired submission storage files pruned",
        )

    def _process_deadlines(self) -> None:
        try:
            summary = self._deadline_worker.process_once()
        except Exception:
            logger.exception("worker deadline task failed; continuing")
            return
        if summary.processed_attempts or summary.processed_enrolments:
            logger.info(
                "deadline expiry processed",
                extra={
                    "attempts": summary.processed_attempts,
                    "enrolments": summary.processed_enrolments,
                    "appointments": summary.cancelled_appointments,
                    "skipped": summary.skipped,
                },
            )

    def _process_reminders(self) -> None:
        try:
            summary = self._reminders.process_once()
        except Exception:
            logger.exception("worker reminder task failed; continuing")
            return
        logger.info(
            "submission reminders evaluated",
            extra={
                "scanned_student": summary.scanned_student,
                "scanned_approver": summary.scanned_approver,
                "student_enqueued": summary.student_enqueued,
                "approver_enqueued": summary.approver_enqueued,
                "total": summary.total,
            },
        )

    def process_once(self) -> DispatchSummary:
        """Process one due batch and any due maintenance. Exposed for tests."""

        if self._maintenance_due():
            self._last_maintenance = self._clock()
            self.run_maintenance()
        summary = self._dispatcher.process_batch(on_progress=self._touch_heartbeat)
        self._scheduler.process_next(on_progress=self._touch_heartbeat)
        self._process_deadlines()
        self._process_reminders()
        return summary

    def run(self) -> None:
        """Validate the schema and dispatch until stopped."""

        require_current_schema(self._database)
        require_solver_available()
        logger.info(
            "worker started",
            extra={
                "environment": self._settings.environment,
                "email_provider": self._email_port.provider_name,
            },
        )
        while not self._stop.is_set():
            self._touch_heartbeat()
            try:
                self._database.ping()
                summary = self.process_once()
                if summary.claimed or summary.lease_expired:
                    logger.info(
                        "outbox batch processed",
                        extra={
                            "claimed": summary.claimed,
                            "sent": summary.sent,
                            "deduplicated": summary.deduplicated,
                            "failed": summary.failed,
                            "dead_lettered": summary.dead_lettered,
                            "lease_expired": summary.lease_expired,
                        },
                    )
            except Exception:
                logger.exception("worker iteration failed")
            logger.debug("worker heartbeat")
            self._stop.wait(self._settings.outbox_poll_interval_seconds)
        logger.info("worker stopped")


_worker: Worker | None = None


def _handle_stop(signum: int, frame: FrameType | None) -> None:
    del signum, frame
    logger.info("worker shutdown requested")
    if _worker is not None:
        _worker.request_stop()


def main() -> None:
    """Run the worker process."""

    global _worker

    configure_logging(base_settings.log_level)
    signal.signal(signal.SIGINT, _handle_stop)
    signal.signal(signal.SIGTERM, _handle_stop)

    database = Database(base_settings.database_url)
    _worker = Worker(database)
    try:
        _worker.run()
    finally:
        database.dispose()
        _worker = None


if __name__ == "__main__":
    main()
