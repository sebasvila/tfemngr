"""Background worker for durable outbox dispatch.

The process validates the schema, claims due events, performs email I/O
outside database transactions, records retries, and writes a heartbeat for the
container health check.
"""

from __future__ import annotations

import logging
import signal
import time
from pathlib import Path
from threading import Event
from types import FrameType

from backend.config import Settings
from backend.config import settings as base_settings
from backend.modules.identity.access import disable_expired_accounts
from backend.modules.notifications.dispatcher import DispatchSummary, OutboxDispatcher
from backend.modules.topics.inactivity import expire_inactive_topics
from backend.platform.db import Database
from backend.platform.logging import configure_logging
from backend.platform.mail import EmailPort, build_email_port
from backend.platform.schema import require_current_schema

logger = logging.getLogger(__name__)

HEARTBEAT_PATH = Path(base_settings.runtime_dir) / "worker-heartbeat"


class Worker:
    """Run the outbox loop until a stop signal arrives."""

    def __init__(
        self,
        database: Database,
        *,
        heartbeat_path: Path = HEARTBEAT_PATH,
        email_port: EmailPort | None = None,
        app_settings: Settings | None = None,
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
        self._stop = Event()

    def request_stop(self) -> None:
        """Ask the loop to stop after the current iteration."""

        self._stop.set()

    def _touch_heartbeat(self) -> None:
        try:
            self._heartbeat_path.write_text(str(time.time()), encoding="utf-8")
        except OSError:
            logger.exception("worker heartbeat write failed")

    def process_once(self) -> DispatchSummary:
        """Process one due batch and expiry transition. Exposed for tests."""

        disabled = disable_expired_accounts(self._database)
        if disabled:
            logger.info("expired account access disabled", extra={"count": disabled})
        inactive_topics = expire_inactive_topics(self._database)
        if inactive_topics:
            logger.info(
                "inactive topics returned to draft",
                extra={"count": inactive_topics},
            )
        return self._dispatcher.process_batch(on_progress=self._touch_heartbeat)

    def run(self) -> None:
        """Validate the schema and dispatch until stopped."""

        require_current_schema(self._database)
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
