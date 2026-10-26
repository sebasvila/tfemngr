"""API projections for the operational outbox view."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field

from backend.modules.notifications.contracts import EmailLocale
from backend.modules.notifications.models import DeliveryStatus, OutboxStatus


class OutboxEventRead(BaseModel):
    """Operational projection of one outbox event."""

    id: str
    event_type: str
    schema_version: int
    aggregate_type: str
    aggregate_id: str
    dedupe_key: str
    status: OutboxStatus
    attempts: int
    max_attempts: int
    available_at: datetime
    claimed_by: str | None
    last_error: str | None
    request_id: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    recipient: EmailStr | None = None
    template_key: str | None = None
    locale: EmailLocale | None = None


class EmailDeliveryRead(BaseModel):
    """One recorded email delivery attempt."""

    id: str
    attempt: int
    status: DeliveryStatus
    recipient: EmailStr
    template_key: str
    template_version: int
    locale: EmailLocale
    provider: str
    provider_message_id: str | None
    error: str | None
    created_at: datetime


class OutboxEventDetail(OutboxEventRead):
    """Full event payload and its delivery attempts."""

    payload: dict[str, Any]
    deliveries: list[EmailDeliveryRead]


class OutboxEventList(BaseModel):
    """Paginated outbox event list."""

    items: list[OutboxEventRead]
    total: int
    limit: int
    offset: int


class TestEmailRequest(BaseModel):
    """Request one test notification through the durable email path."""

    recipient: EmailStr
    locale: EmailLocale = EmailLocale.CA
    dedupe_key: str | None = Field(default=None, min_length=1, max_length=200)


class TestEmailResponse(BaseModel):
    """The queued event and whether an existing dedupe key was reused."""

    event: OutboxEventRead
    deduplicated: bool


class OutboxRetryResponse(BaseModel):
    """A dead-letter event returned to the worker queue."""

    event: OutboxEventRead
