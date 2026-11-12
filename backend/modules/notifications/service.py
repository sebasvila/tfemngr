"""Application service for durable email intents and the outbox view."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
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
from backend.modules.notifications.schemas import (
    EmailDeliveryRead,
    OutboxEventDetail,
    OutboxEventList,
    OutboxEventRead,
    OutboxRetryResponse,
    TestEmailRequest,
    TestEmailResponse,
)
from backend.modules.notifications.templates import (
    TEST_TEMPLATE_KEY,
    TEST_TEMPLATE_VERSION,
)
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException
from backend.shared.ids import new_uuid7_str
from backend.shared.time import utc_now


def _forbidden() -> ProblemException:
    return ProblemException(
        status_code=403,
        code=ErrorCode.NOT_AUTHORIZED,
        detail="You do not have permission to perform this action.",
    )


def _not_found() -> ProblemException:
    return ProblemException(
        status_code=404,
        code=ErrorCode.NOT_FOUND,
        detail="The outbox event does not exist.",
    )


def _conflict(detail: str) -> ProblemException:
    return ProblemException(status_code=409, code=ErrorCode.CONFLICT, detail=detail)


def _payload_dict(event: OutboxEvent) -> dict[str, Any]:
    try:
        value = json.loads(event.payload_json)
    except (TypeError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _event_read(event: OutboxEvent) -> OutboxEventRead:
    payload = _payload_dict(event)
    recipient = payload.get("recipient")
    template_key = payload.get("template_key")
    locale = payload.get("locale")
    return OutboxEventRead(
        id=event.id,
        event_type=event.event_type,
        schema_version=event.schema_version,
        aggregate_type=event.aggregate_type,
        aggregate_id=event.aggregate_id,
        dedupe_key=event.dedupe_key,
        status=OutboxStatus(event.status),
        attempts=event.attempts,
        max_attempts=event.max_attempts,
        available_at=event.available_at,
        claimed_by=event.claimed_by,
        last_error=event.last_error,
        request_id=event.request_id,
        created_at=event.created_at,
        updated_at=event.updated_at,
        completed_at=event.completed_at,
        recipient=recipient if isinstance(recipient, str) else None,
        template_key=template_key if isinstance(template_key, str) else None,
        locale=EmailLocale(locale) if locale in {item.value for item in EmailLocale} else None,
    )


def _delivery_read(delivery: EmailDelivery) -> EmailDeliveryRead:
    return EmailDeliveryRead(
        id=delivery.id,
        attempt=delivery.attempt,
        status=DeliveryStatus(delivery.status),
        recipient=delivery.recipient,
        template_key=delivery.template_key,
        template_version=delivery.template_version,
        locale=EmailLocale(delivery.locale),
        provider=delivery.provider,
        provider_message_id=delivery.provider_message_id,
        error=delivery.error,
        created_at=delivery.created_at,
    )


def enqueue_email_in_transaction(
    session: Session,
    *,
    recipient: str,
    locale: EmailLocale,
    template_key: str,
    template_version: int,
    variables: dict[str, str],
    dedupe_key: str,
    max_attempts: int,
    request_id: str | None = None,
    aggregate_type: str = "notification",
    aggregate_id: str | None = None,
) -> tuple[OutboxEvent, bool]:
    """Write an email intent in the caller's transaction.

    Returns the event and whether it was newly created. The unique dedupe key
    makes retries and repeated domain commands idempotent. Callers must not
    perform network I/O after invoking this helper; the worker sends later.
    """

    existing = repository.get_event_by_dedupe_key(session, dedupe_key)
    if existing is not None:
        return existing, False

    payload = EmailRequestedPayload(
        recipient=recipient,
        locale=locale,
        template_key=template_key,
        template_version=template_version,
        variables=variables,
    )
    event_id = new_uuid7_str()
    event = OutboxEvent(
        id=event_id,
        event_type=EMAIL_REQUESTED_EVENT_TYPE,
        schema_version=EMAIL_EVENT_SCHEMA_VERSION,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id or event_id,
        dedupe_key=dedupe_key,
        payload_json=payload.model_dump_json(),
        request_id=request_id,
        status=OutboxStatus.PENDING.value,
        max_attempts=max_attempts,
        available_at=utc_now(),
    )
    try:
        with session.begin_nested():
            session.add(event)
            session.flush()
    except IntegrityError:
        existing = repository.get_event_by_dedupe_key(session, dedupe_key)
        if existing is None:
            raise
        return existing, False
    return event, True


class OutboxService:
    """Operational queries and privileged actions over the durable outbox."""

    def __init__(self, database: Database, *, max_attempts: int = 6) -> None:
        self.database = database
        self.max_attempts = max_attempts

    def _require(self, actor: Actor, permission: Permission) -> None:
        if not actor.has(permission):
            raise _forbidden()

    def list_events(
        self,
        actor: Actor,
        *,
        status: OutboxStatus | None,
        event_type: str | None,
        limit: int,
        offset: int,
    ) -> OutboxEventList:
        self._require(actor, Permission.OUTBOX_READ)
        with self.database.read_session() as session:
            rows, total = repository.list_events(
                session,
                status=status,
                event_type=event_type,
                limit=limit,
                offset=offset,
            )
            return OutboxEventList(
                items=[_event_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_event(self, actor: Actor, event_id: str) -> OutboxEventDetail:
        self._require(actor, Permission.OUTBOX_READ)
        with self.database.read_session() as session:
            event = repository.get_event(session, event_id)
            if event is None:
                raise _not_found()
            base = _event_read(event)
            deliveries = repository.list_deliveries(session, event_id)
            return OutboxEventDetail(
                **base.model_dump(),
                payload=_payload_dict(event),
                deliveries=[_delivery_read(delivery) for delivery in deliveries],
            )

    def enqueue_test_email(
        self,
        actor: Actor,
        payload: TestEmailRequest,
        context: RequestContext,
    ) -> TestEmailResponse:
        self._require(actor, Permission.OUTBOX_MANAGE)
        dedupe_key = payload.dedupe_key or f"test-email:{new_uuid7_str()}"
        with self.database.write_session() as session:
            event, created = enqueue_email_in_transaction(
                session,
                recipient=str(payload.recipient),
                locale=payload.locale,
                template_key=TEST_TEMPLATE_KEY,
                template_version=TEST_TEMPLATE_VERSION,
                variables={"recipient": str(payload.recipient)},
                dedupe_key=dedupe_key,
                max_attempts=self.max_attempts,
                request_id=context.request_id,
            )
            if created:
                record_audit(
                    session,
                    action="outbox.email.enqueued",
                    entity_type="outbox_event",
                    entity_id=event.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={
                        "event_type": event.event_type,
                        "recipient": str(payload.recipient),
                        "locale": payload.locale.value,
                        "template_key": TEST_TEMPLATE_KEY,
                        "template_version": TEST_TEMPLATE_VERSION,
                        "dedupe_key": dedupe_key,
                    },
                )
            return TestEmailResponse(event=_event_read(event), deduplicated=not created)

    def retry_dead_letter(
        self,
        actor: Actor,
        event_id: str,
        context: RequestContext,
    ) -> OutboxRetryResponse:
        self._require(actor, Permission.OUTBOX_MANAGE)
        with self.database.write_session() as session:
            event = repository.get_event(session, event_id)
            if event is None:
                raise _not_found()
            if event.status != OutboxStatus.DEAD_LETTER.value:
                raise _conflict("Only dead-letter events can be retried.")
            before = {
                "status": event.status,
                "attempts": event.attempts,
                "last_error": event.last_error,
            }
            event.status = OutboxStatus.PENDING.value
            event.max_attempts = event.attempts + self.max_attempts
            event.available_at = utc_now()
            event.claimed_at = None
            event.claimed_by = None
            event.lease_expires_at = None
            event.completed_at = None
            event.last_error = None
            event.updated_at = utc_now()
            session.flush()
            record_audit(
                session,
                action="outbox.event.retried",
                entity_type="outbox_event",
                entity_id=event.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={
                    "status": event.status,
                    "attempts": event.attempts,
                    "max_attempts": event.max_attempts,
                    "dedupe_key": event.dedupe_key,
                },
            )
            return OutboxRetryResponse(event=_event_read(event))
