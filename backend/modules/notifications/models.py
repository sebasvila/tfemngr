"""Persistence models for the transactional outbox and email attempts."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.platform.db import Base
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import PAGE_MAX_CHARS
from backend.shared.time import UTCDateTime, utc_now


class OutboxStatus(StrEnum):
    """Lifecycle of one durable side-effect event."""

    PENDING = "PENDING"
    CLAIMED = "CLAIMED"
    COMPLETED = "COMPLETED"
    DEAD_LETTER = "DEAD_LETTER"


class DeliveryStatus(StrEnum):
    """Outcome of one email delivery attempt."""

    SENT = "SENT"
    FAILED = "FAILED"


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_OUTBOX_STATUS_VALUES = _values(OutboxStatus)
_DELIVERY_STATUS_VALUES = _values(DeliveryStatus)


class OutboxEvent(Base):
    """A side effect written in the same transaction as the state change."""

    __tablename__ = "outbox_event"
    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_outbox_event_dedupe_key"),
        CheckConstraint(
            f"last_error IS NULL OR length(last_error) <= {PAGE_MAX_CHARS}",
            name="ck_outbox_event_last_error",
        ),
        CheckConstraint(
            f"status IN ({_OUTBOX_STATUS_VALUES})",
            name="ck_outbox_event_status",
        ),
        CheckConstraint("schema_version >= 1", name="ck_outbox_event_schema_version"),
        CheckConstraint("attempts >= 0", name="ck_outbox_event_attempts"),
        CheckConstraint("max_attempts >= 1", name="ck_outbox_event_max_attempts"),
        Index("ix_outbox_event_status_available", "status", "available_at"),
        Index("ix_outbox_event_aggregate", "aggregate_type", "aggregate_id"),
        Index("ix_outbox_event_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    aggregate_type: Mapped[str] = mapped_column(String(80), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(36), nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(200), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=OutboxStatus.PENDING.value,
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    available_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
    )
    claimed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    claimed_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    lease_expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    def __repr__(self) -> str:
        return f"OutboxEvent(event_type={self.event_type!r}, status={self.status!r})"


class EmailDelivery(Base):
    """One provider attempt for an email outbox event."""

    __tablename__ = "email_delivery"
    __table_args__ = (
        UniqueConstraint(
            "outbox_event_id",
            "attempt",
            name="uq_email_delivery_event_attempt",
        ),
        CheckConstraint(
            f"status IN ({_DELIVERY_STATUS_VALUES})",
            name="ck_email_delivery_status",
        ),
        CheckConstraint("attempt >= 1", name="ck_email_delivery_attempt"),
        CheckConstraint("template_version >= 1", name="ck_email_delivery_template_version"),
        Index("ix_email_delivery_status", "status"),
        Index("ix_email_delivery_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    outbox_event_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("outbox_event.id", ondelete="CASCADE"),
        nullable=False,
    )
    attempt: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    recipient: Mapped[str] = mapped_column(String(320), nullable=False)
    template_key: Mapped[str] = mapped_column(String(80), nullable=False)
    template_version: Mapped[int] = mapped_column(Integer, nullable=False)
    locale: Mapped[str] = mapped_column(String(8), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    provider_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)

    def __repr__(self) -> str:
        return f"EmailDelivery(attempt={self.attempt}, status={self.status!r})"
