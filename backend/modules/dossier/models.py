"""Persistence models for dossier access grants and sensitive access logs."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.platform.db import Base
from backend.shared.domain import (
    AccessGrantRevocationReason,
    SubmissionAccessKind,
    SubmissionAccessRoleScope,
    SubmissionVersionStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_REVOCATION_REASONS = _values(AccessGrantRevocationReason)
_ACCESS_KINDS = _values(SubmissionAccessKind)
_ROLE_SCOPES = _values(SubmissionAccessRoleScope)
_VERSION_STATUSES = _values(SubmissionVersionStatus)
_ACTIVE_GRANT_SQL = "revoked_at IS NULL"


class SubmissionAccessGrant(Base):
    """Access entitlement for one current committee member to the approved dossier."""

    __tablename__ = "submission_access_grant"
    __table_args__ = (
        CheckConstraint(
            f"revocation_reason IS NULL OR revocation_reason IN ({_REVOCATION_REASONS})",
            name="ck_submission_access_grant_reason",
        ),
        CheckConstraint(
            "(revoked_at IS NULL AND revocation_reason IS NULL AND revoked_by_user_id IS NULL) "
            "OR (revoked_at IS NOT NULL AND revocation_reason IS NOT NULL)",
            name="ck_submission_access_grant_revocation",
        ),
        CheckConstraint("version >= 1", name="ck_submission_access_grant_version"),
        Index(
            "uq_submission_access_grant_active",
            "submission_version_id",
            "teacher_id",
            unique=True,
            sqlite_where=text(_ACTIVE_GRANT_SQL),
            postgresql_where=text(_ACTIVE_GRANT_SQL),
        ),
        Index("ix_submission_access_grant_attempt_id", "attempt_id"),
        Index("ix_submission_access_grant_submission_version_id", "submission_version_id"),
        Index("ix_submission_access_grant_teacher_id", "teacher_id"),
        Index("ix_submission_access_grant_source_committee_id", "source_committee_id"),
        Index("ix_submission_access_grant_revoked_at", "revoked_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    attempt_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_attempt.id", ondelete="RESTRICT"),
        nullable=False,
    )
    submission_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("submission_version.id", ondelete="RESTRICT"),
        nullable=False,
    )
    teacher_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source_committee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("committee.id", ondelete="RESTRICT"),
        nullable=False,
    )
    granted_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    granted_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    revoked_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    revocation_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    version: Mapped[int] = mapped_column(Integer(), nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}


class SubmissionAccessLog(Base):
    """Append-only sensitive access record for submission and dossier reads."""

    __tablename__ = "submission_access_log"
    __table_args__ = (
        CheckConstraint(
            f"access_kind IN ({_ACCESS_KINDS})",
            name="ck_submission_access_log_kind",
        ),
        CheckConstraint(
            f"role_scope IN ({_ROLE_SCOPES})",
            name="ck_submission_access_log_role_scope",
        ),
        CheckConstraint(
            f"version_status IN ({_VERSION_STATUSES})",
            name="ck_submission_access_log_version_status",
        ),
        CheckConstraint(
            "(access_kind IN ('FILE_DOWNLOAD', 'DOSSIER_FILE_DOWNLOAD') "
            "AND file_object_id IS NOT NULL) OR "
            "(access_kind IN ('REVIEW_VIEW', 'EXCEPTIONAL_REVIEW_VIEW', 'DOSSIER_VIEW') "
            "AND file_object_id IS NULL)",
            name="ck_submission_access_log_file_linkage",
        ),
        CheckConstraint(
            "((access_kind IN ('DOSSIER_VIEW', 'DOSSIER_FILE_DOWNLOAD') "
            "AND role_scope = 'current_committee' AND access_grant_id IS NOT NULL) OR "
            "(access_kind IN ('DOSSIER_VIEW', 'DOSSIER_FILE_DOWNLOAD') "
            "AND role_scope IN ('vicdean_oversight', 'degree_coordinator_oversight') "
            "AND access_grant_id IS NULL) OR "
            "(access_kind IN ('FILE_DOWNLOAD', 'REVIEW_VIEW', 'EXCEPTIONAL_REVIEW_VIEW') "
            "AND access_grant_id IS NULL))",
            name="ck_submission_access_log_grant_linkage",
        ),
        Index(
            "ix_submission_access_log_version_occurred",
            "submission_version_id",
            "occurred_at",
            "id",
        ),
        Index(
            "ix_submission_access_log_attempt_occurred",
            "attempt_id",
            "occurred_at",
        ),
        Index(
            "ix_submission_access_log_actor_occurred",
            "actor_user_id",
            "occurred_at",
        ),
        Index(
            "ix_submission_access_log_grant_occurred",
            "access_grant_id",
            "occurred_at",
        ),
        Index(
            "ix_submission_access_log_file_occurred",
            "file_object_id",
            "occurred_at",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    actor_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    attempt_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_attempt.id", ondelete="RESTRICT"),
        nullable=False,
    )
    submission_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("submission.id", ondelete="RESTRICT"),
        nullable=False,
    )
    submission_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("submission_version.id", ondelete="RESTRICT"),
        nullable=False,
    )
    file_object_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("file_object.id", ondelete="RESTRICT"),
        nullable=True,
    )
    access_grant_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("submission_access_grant.id", ondelete="RESTRICT"),
        nullable=True,
    )
    access_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    role_scope: Mapped[str] = mapped_column(String(32), nullable=False)
    version_status: Mapped[str] = mapped_column(String(16), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)


__all__ = ["SubmissionAccessGrant", "SubmissionAccessLog"]
