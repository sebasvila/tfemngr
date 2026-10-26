"""Versioned outbox event contracts."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, EmailStr, Field

EMAIL_REQUESTED_EVENT_TYPE = "notification.email.requested"
EMAIL_EVENT_SCHEMA_VERSION = 1


class EmailLocale(StrEnum):
    """Locales supported by the Phase 0 notification templates."""

    CA = "ca"
    EN = "en"


class EmailRequestedPayload(BaseModel):
    """Payload for an email delivery event.

    The event stores the rendered template inputs rather than a rendered body,
    so a template correction can be applied before the worker sends a pending
    message. Sent messages remain represented by their immutable delivery row.
    """

    recipient: EmailStr
    locale: EmailLocale
    template_key: str = Field(min_length=1, max_length=80)
    template_version: int = Field(ge=1)
    variables: dict[str, str] = Field(default_factory=dict)
