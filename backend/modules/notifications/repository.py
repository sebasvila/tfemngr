"""Persistence helpers for outbox events and email attempts."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.modules.notifications.models import (
    DeliveryStatus,
    EmailDelivery,
    OutboxEvent,
    OutboxStatus,
)


def get_event(session: Session, event_id: str) -> OutboxEvent | None:
    return session.get(OutboxEvent, event_id)


def get_event_by_dedupe_key(session: Session, dedupe_key: str) -> OutboxEvent | None:
    return session.scalar(select(OutboxEvent).where(OutboxEvent.dedupe_key == dedupe_key))


def list_events(
    session: Session,
    *,
    status: OutboxStatus | None,
    event_type: str | None,
    limit: int,
    offset: int,
) -> tuple[list[OutboxEvent], int]:
    filters = []
    if status is not None:
        filters.append(OutboxEvent.status == status.value)
    if event_type:
        filters.append(OutboxEvent.event_type == event_type)

    statement = select(OutboxEvent)
    count_statement = select(func.count()).select_from(OutboxEvent)
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    rows = session.scalars(
        statement.order_by(OutboxEvent.created_at.desc()).limit(limit).offset(offset)
    ).all()
    total = session.scalar(count_statement) or 0
    return list(rows), total


def list_deliveries(session: Session, event_id: str) -> list[EmailDelivery]:
    return list(
        session.scalars(
            select(EmailDelivery)
            .where(EmailDelivery.outbox_event_id == event_id)
            .order_by(EmailDelivery.attempt)
        ).all()
    )


def get_delivery_for_attempt(
    session: Session,
    *,
    event_id: str,
    attempt: int,
) -> EmailDelivery | None:
    return session.scalar(
        select(EmailDelivery).where(
            EmailDelivery.outbox_event_id == event_id,
            EmailDelivery.attempt == attempt,
        )
    )


def has_sent_delivery(session: Session, event_id: str) -> bool:
    return (
        session.scalar(
            select(func.count())
            .select_from(EmailDelivery)
            .where(
                EmailDelivery.outbox_event_id == event_id,
                EmailDelivery.status == DeliveryStatus.SENT.value,
            )
        )
        or 0
    ) > 0
