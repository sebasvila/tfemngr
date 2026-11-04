"""API schemas for foundation policy settings."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TopicInactivitySettingRead(BaseModel):
    terms: int
    version: int
    updated_at: datetime | None


class TopicInactivitySettingUpdate(BaseModel):
    terms: int = Field(ge=1, le=12)
    version: int = Field(ge=1)


class AdminSettingsRead(BaseModel):
    topic_inactivity: TopicInactivitySettingRead
