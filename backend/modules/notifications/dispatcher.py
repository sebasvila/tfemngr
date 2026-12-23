"""Worker-side outbox claiming, dispatch, retry, and dead-letter handling."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import and_, or_, select

from backend.config import Settings
from backend.modules.admin.repository import email_signature
from backend.modules.notifications import repository
from backend.modules.notifications.contracts import (
    EMAIL_EVENT_SCHEMA_VERSION,
    EMAIL_REQUESTED_EVENT_TYPE,
    EmailLocale,
    EmailRequestedPayload,
)
from backend.modules.notifications.models import (
    DeliveryStatus,
    EmailDelivery,
    OutboxEvent,
    OutboxStatus,
)
from backend.modules.notifications.templates import render_template
from backend.platform.db import Database
from backend.platform.mail import EmailPort, EmailSendResult
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import PAGE_MAX_CHARS
from backend.shared.time import utc_now

logger = logging.getLogger(__name__)

_ERROR_LIMIT = PAGE_MAX_CHARS


@dataclass(frozen=True)
class ClaimedEvent:
    """An event leased to one worker for network delivery."""

    id: str
    event_type: str
    schema_version: int
    aggregate_type: str
    aggregate_id: str
    dedupe_key: str
    payload_json: str
    request_id: str | None
    attempts: int
    max_attempts: int


@dataclass(frozen=True)
class DispatchOutcome:
    """Successful dispatch details, or a deduplicated completion."""

    sent: bool
    result: EmailSendResult | None = None


@dataclass
class DispatchSummary:
    """Counts returned to the worker loop and tests."""

    claimed: int = 0
    sent: int = 0
    deduplicated: int = 0
    failed: int = 0
    dead_lettered: int = 0
    lease_expired: int = 0

    @property
    def processed(self) -> int:
        return self.sent + self.deduplicated


def _safe_error(exc: BaseException, settings: Settings) -> str:
    message = f"{type(exc).__name__}: {exc}"
    password = settings.smtp_password
    if password is not None:
        value = password.get_secret_value()
        if value:
            message = message.replace(value, "***")
    return message[:_ERROR_LIMIT]


def _payload_dict(payload_json: str) -> dict[str, Any]:
    try:
        value = json.loads(payload_json)
    except (TypeError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _delivery_fields(payload: dict[str, Any]) -> tuple[str, str, int, str]:
    """Extract safe delivery metadata even when a payload is malformed."""

    recipient = str(payload.get("recipient") or "")[:320]
    template_key = str(payload.get("template_key") or "")[:80]
    try:
        template_version = max(1, int(payload.get("template_version", 1)))
    except (TypeError, ValueError):
        template_version = 1
    locale = str(payload.get("locale") or EmailLocale.CA.value)[:8]
    return recipient, template_key, template_version, locale


class OutboxDispatcher:
    """Claim outbox events, deliver side effects, and finalize each attempt.

    The claim transaction and the completion transaction are separate. No
    network call is made while a database write transaction is open.
    """

    def __init__(
        self,
        database: Database,
        email_port: EmailPort,
        settings: Settings,
        *,
        worker_id: str | None = None,
    ) -> None:
        self.database = database
        self.email_port = email_port
        self.settings = settings
        self.worker_id = worker_id or f"worker-{new_uuid7_str()}"

    def process_batch(
        self,
        *,
        now: datetime | None = None,
        on_progress: Callable[[], None] | None = None,
    ) -> DispatchSummary:
        """Claim and deliver one batch of due events."""

        current_time = now or utc_now()
        summary = DispatchSummary()
        if not self._has_due_event(current_time):
            return summary
        claimed, expired = self._claim(current_time)
        summary.claimed = len(claimed)
        summary.lease_expired = expired

        for event in claimed:
            self._progress(on_progress)
            try:
                outcome = self._dispatch(event, current_time)
                completed = self._complete(event, outcome, current_time)
                if not completed:
                    logger.warning(
                        "outbox lease was lost before completion",
                        extra={"event_id": event.id, "request_id": event.request_id},
                    )
                    continue
                if outcome.sent:
                    summary.sent += 1
                else:
                    summary.deduplicated += 1
                logger.info(
                    "outbox event completed",
                    extra={
                        "event_id": event.id,
                        "request_id": event.request_id,
                        "attempts": event.attempts,
                        "deduplicated": not outcome.sent,
                    },
                )
            except Exception as exc:
                logger.exception(
                    "outbox delivery failed",
                    extra={"event_id": event.id, "request_id": event.request_id},
                )
                dead = self._fail(event, exc, current_time)
                summary.failed += 1
                if dead:
                    summary.dead_lettered += 1
            self._progress(on_progress)

        return summary

    @staticmethod
    def _progress(on_progress: Callable[[], None] | None) -> None:
        if on_progress is not None:
            on_progress()

    @staticmethod
    def _due_condition(now: datetime) -> Any:
        return or_(
            and_(
                OutboxEvent.status == OutboxStatus.PENDING.value,
                OutboxEvent.available_at <= now,
            ),
            and_(
                OutboxEvent.status == OutboxStatus.CLAIMED.value,
                OutboxEvent.lease_expires_at.is_not(None),
                OutboxEvent.lease_expires_at <= now,
            ),
        )

    def _has_due_event(self, now: datetime) -> bool:
        """Check for due work without taking the SQLite write lock."""

        with self.database.read_session() as session:
            return (
                session.scalar(select(OutboxEvent.id).where(self._due_condition(now)).limit(1))
                is not None
            )

    def _claim(self, now: datetime) -> tuple[list[ClaimedEvent], int]:
        statement = (
            select(OutboxEvent)
            .where(self._due_condition(now))
            .order_by(OutboxEvent.available_at, OutboxEvent.created_at)
            .limit(self.settings.outbox_batch_size)
        )
        if self.database.write_engine.dialect.name != "sqlite":
            statement = statement.with_for_update(skip_locked=True)

        claimed: list[ClaimedEvent] = []
        expired = 0
        with self.database.write_session() as session:
            rows = session.scalars(statement).all()
            for row in rows:
                if row.attempts >= row.max_attempts:
                    row.status = OutboxStatus.DEAD_LETTER.value
                    row.last_error = "Delivery lease expired after the final attempt."
                    row.claimed_at = None
                    row.claimed_by = None
                    row.lease_expires_at = None
                    row.completed_at = None
                    row.updated_at = now
                    expired += 1
                    continue

                row.status = OutboxStatus.CLAIMED.value
                row.attempts += 1
                row.claimed_at = now
                row.claimed_by = self.worker_id
                row.lease_expires_at = now + timedelta(
                    seconds=self.settings.outbox_claim_lease_seconds
                )
                row.updated_at = now
                claimed.append(
                    ClaimedEvent(
                        id=row.id,
                        event_type=row.event_type,
                        schema_version=row.schema_version,
                        aggregate_type=row.aggregate_type,
                        aggregate_id=row.aggregate_id,
                        dedupe_key=row.dedupe_key,
                        payload_json=row.payload_json,
                        request_id=row.request_id,
                        attempts=row.attempts,
                        max_attempts=row.max_attempts,
                    )
                )
            session.flush()
        return claimed, expired

    def _dispatch(self, event: ClaimedEvent, now: datetime) -> DispatchOutcome:
        if event.event_type != EMAIL_REQUESTED_EVENT_TYPE:
            raise ValueError(f"unsupported outbox event type: {event.event_type}")
        if event.schema_version != EMAIL_EVENT_SCHEMA_VERSION:
            raise ValueError(
                f"unsupported {event.event_type} schema version: {event.schema_version}"
            )

        payload = EmailRequestedPayload.model_validate_json(event.payload_json)
        with self.database.read_session() as session:
            already_sent = repository.has_sent_delivery(session, event.id)
        if already_sent:
            logger.info(
                "outbox email already delivered",
                extra={"event_id": event.id, "request_id": event.request_id},
            )
            return DispatchOutcome(sent=False)

        with self.database.read_session() as session:
            signature = email_signature(session, payload.locale)
        message = render_template(
            template_key=payload.template_key,
            template_version=payload.template_version,
            locale=EmailLocale(payload.locale),
            variables=payload.variables,
            sent_at=now,
            signature=signature,
        )
        if message.message_id is None:
            domain = self.settings.smtp_from.partition("@")[2] or "tfemngr.local"
            message = replace(
                message,
                message_id=f"<{event.id}@{domain}>",
            )
        # Network I/O happens after the claim transaction has committed and
        # before the completion transaction starts.
        result = self.email_port.send(message)
        return DispatchOutcome(sent=True, result=result)

    def _complete(
        self,
        event: ClaimedEvent,
        outcome: DispatchOutcome,
        now: datetime,
    ) -> bool:
        with self.database.write_session() as session:
            row = repository.get_event(session, event.id)
            if (
                row is None
                or row.status != OutboxStatus.CLAIMED.value
                or row.claimed_by != self.worker_id
            ):
                return False
            row.status = OutboxStatus.COMPLETED.value
            row.completed_at = now
            row.last_error = None
            row.claimed_at = None
            row.claimed_by = None
            row.lease_expires_at = None
            row.updated_at = now
            if outcome.sent and outcome.result is not None:
                payload = _payload_dict(event.payload_json)
                recipient, template_key, template_version, locale = _delivery_fields(payload)
                existing = repository.get_delivery_for_attempt(
                    session,
                    event_id=event.id,
                    attempt=event.attempts,
                )
                if existing is None:
                    session.add(
                        EmailDelivery(
                            outbox_event_id=event.id,
                            attempt=event.attempts,
                            status=DeliveryStatus.SENT.value,
                            recipient=recipient,
                            template_key=template_key,
                            template_version=template_version,
                            locale=locale,
                            provider=outcome.result.provider,
                            provider_message_id=outcome.result.provider_message_id,
                        )
                    )
            session.flush()
            return True

    def _fail(self, event: ClaimedEvent, exc: BaseException, now: datetime) -> bool:
        message = _safe_error(exc, self.settings)
        with self.database.write_session() as session:
            row = repository.get_event(session, event.id)
            if (
                row is None
                or row.status != OutboxStatus.CLAIMED.value
                or row.claimed_by != self.worker_id
            ):
                return False

            payload = _payload_dict(event.payload_json)
            recipient, template_key, template_version, locale = _delivery_fields(payload)
            existing = repository.get_delivery_for_attempt(
                session,
                event_id=event.id,
                attempt=event.attempts,
            )
            if existing is None:
                session.add(
                    EmailDelivery(
                        outbox_event_id=event.id,
                        attempt=event.attempts,
                        status=DeliveryStatus.FAILED.value,
                        recipient=recipient,
                        template_key=template_key,
                        template_version=template_version,
                        locale=locale,
                        provider=self.email_port.provider_name,
                        error=message,
                    )
                )

            row.last_error = message
            row.claimed_at = None
            row.claimed_by = None
            row.lease_expires_at = None
            row.updated_at = now
            dead = row.attempts >= row.max_attempts
            if dead:
                row.status = OutboxStatus.DEAD_LETTER.value
                row.completed_at = None
            else:
                delay = min(
                    self.settings.outbox_retry_base_seconds * (2 ** (row.attempts - 1)),
                    self.settings.outbox_retry_max_seconds,
                )
                row.status = OutboxStatus.PENDING.value
                row.available_at = now + timedelta(seconds=delay)
            session.flush()
            return dead
