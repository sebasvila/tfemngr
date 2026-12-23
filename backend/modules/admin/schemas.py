"""API schemas for foundation policy settings."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from backend.shared.text_limits import LINE_MAX_CHARS


class TopicInactivitySettingRead(BaseModel):
    terms: int
    version: int
    updated_at: datetime | None


class TopicInactivitySettingUpdate(BaseModel):
    terms: int = Field(ge=1, le=12)
    version: int = Field(ge=1)


class DefendedRetentionSettingRead(BaseModel):
    days: int
    version: int
    updated_at: datetime | None


class DefendedRetentionSettingUpdate(BaseModel):
    days: int = Field(ge=0, le=365)
    version: int = Field(ge=1)


class EmailSignatureRead(BaseModel):
    ca: str
    en: str
    max_length: int
    version: int
    updated_at: datetime | None


class EmailSignatureUpdate(BaseModel):
    ca: str = Field(max_length=LINE_MAX_CHARS)
    en: str = Field(max_length=LINE_MAX_CHARS)
    version: int = Field(ge=1)


class AdminSettingsRead(BaseModel):
    topic_inactivity: TopicInactivitySettingRead
    defended_retention: DefendedRetentionSettingRead
    email_signature: EmailSignatureRead | None = None
