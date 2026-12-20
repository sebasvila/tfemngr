"""Persistence models for submissions, versions, and stored file metadata."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.platform.db import Base
from backend.shared.domain import (
    SubmissionFileKind,
    SubmissionStatus,
    SubmissionVersionStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_SUBMISSION_STATUS_VALUES = _values(SubmissionStatus)
_SUBMISSION_VERSION_STATUS_VALUES = _values(SubmissionVersionStatus)
_SUBMISSION_FILE_KIND_VALUES = _values(SubmissionFileKind)
_ACTIVE_VERSION_SQL = f"status = '{SubmissionVersionStatus.ACTIVE.value}'"
_APPROVED_VERSION_SQL = "approved_at IS NOT NULL"


class Submission(Base):
    """One thesis-attempt submission aggregate."""

    __tablename__ = "submission"
    __table_args__ = (
        UniqueConstraint("attempt_id", name="uq_submission_attempt"),
        CheckConstraint(
            f"status IN ({_SUBMISSION_STATUS_VALUES})",
            name="ck_submission_status",
        ),
        CheckConstraint(
            "(status = 'OPEN' AND locked_at IS NULL) OR "
            "(status = 'LOCKED' AND locked_at IS NOT NULL)",
            name="ck_submission_status_lock",
        ),
        CheckConstraint("version >= 1", name="ck_submission_version"),
        Index("ix_submission_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    attempt_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_attempt.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=SubmissionStatus.OPEN.value,
    )
    locked_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    locked_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    version: Mapped[int] = mapped_column(Integer(), nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self) -> str:
        return f"Submission(attempt_id={self.attempt_id!r}, status={self.status!r})"


class SubmissionVersion(Base):
    """One immutable committed submission version."""

    __tablename__ = "submission_version"
    __table_args__ = (
        UniqueConstraint(
            "submission_id",
            "version_number",
            name="uq_submission_version_number",
        ),
        UniqueConstraint(
            "uploaded_by_user_id",
            "upload_idempotency_key",
            name="uq_submission_version_idempotency",
        ),
        CheckConstraint(
            f"status IN ({_SUBMISSION_VERSION_STATUS_VALUES})",
            name="ck_submission_version_status",
        ),
        CheckConstraint("version_number >= 1", name="ck_submission_version_number"),
        CheckConstraint(
            "status <> 'SUPERSEDED' OR superseded_at IS NOT NULL",
            name="ck_submission_version_superseded_at",
        ),
        Index(
            "uq_submission_version_active",
            "submission_id",
            unique=True,
            sqlite_where=text(_ACTIVE_VERSION_SQL),
            postgresql_where=text(_ACTIVE_VERSION_SQL),
        ),
        Index(
            "uq_submission_version_approved",
            "submission_id",
            unique=True,
            sqlite_where=text(_APPROVED_VERSION_SQL),
            postgresql_where=text(_APPROVED_VERSION_SQL),
        ),
        Index("ix_submission_version_submission_id", "submission_id"),
        Index(
            "ix_submission_version_submission_status",
            "submission_id",
            "status",
        ),
        Index("ix_submission_version_approved_at", "approved_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    submission_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("submission.id", ondelete="RESTRICT"),
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer(), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=SubmissionVersionStatus.ACTIVE.value,
    )
    uploaded_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    upload_idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    upload_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    superseded_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    def __repr__(self) -> str:
        return (
            f"SubmissionVersion(submission_id={self.submission_id!r}, "
            f"version_number={self.version_number!r}, status={self.status!r})"
        )


class FileObject(Base):
    """Immutable metadata for one stored content-addressed file object."""

    __tablename__ = "file_object"
    __table_args__ = (
        UniqueConstraint(
            "submission_version_id",
            "file_kind",
            name="uq_file_object_version_kind",
        ),
        CheckConstraint(
            f"file_kind IN ({_SUBMISSION_FILE_KIND_VALUES})",
            name="ck_file_object_kind",
        ),
        CheckConstraint("size_bytes > 0", name="ck_file_object_size"),
        CheckConstraint("length(sha256) = 64", name="ck_file_object_sha256"),
        Index("ix_file_object_submission_version_id", "submission_version_id"),
        Index("ix_file_object_sha256", "sha256"),
        Index("ix_file_object_storage_key", "storage_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    submission_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("submission_version.id", ondelete="RESTRICT"),
        nullable=False,
    )
    file_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    media_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer(), nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(255), nullable=False)
    uploaded_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)

    def __repr__(self) -> str:
        return f"FileObject(kind={self.file_kind!r}, size_bytes={self.size_bytes!r})"
