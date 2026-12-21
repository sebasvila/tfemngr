"""API schemas for submission versions and file metadata."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from backend.shared.domain import (
    SubmissionFileKind,
    SubmissionStatus,
    SubmissionVersionStatus,
)


class SubmissionFileRead(BaseModel):
    id: str
    file_kind: SubmissionFileKind
    original_filename: str
    display_filename: str
    media_type: str
    size_bytes: int
    sha256: str
    created_at: datetime


class SubmissionVersionRead(BaseModel):
    id: str
    submission_id: str
    version_number: int
    status: SubmissionVersionStatus
    uploaded_by_user_id: str | None
    created_at: datetime
    superseded_at: datetime | None
    approved_at: datetime | None
    files: list[SubmissionFileRead] = Field(default_factory=list)


class SubmissionRead(BaseModel):
    id: str
    attempt_id: str
    status: SubmissionStatus
    locked_at: datetime | None
    version: int
    active_version: SubmissionVersionRead | None
    version_count: int
    created_at: datetime
    updated_at: datetime


class SubmissionVersionList(BaseModel):
    items: list[SubmissionVersionRead]
    total: int
    limit: int
    offset: int


class SubmissionUploadResultRead(BaseModel):
    version: SubmissionVersionRead
    replayed: bool
