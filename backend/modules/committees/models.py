"""Persistence models for committee runs, committees, and members."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.modules.committees.policy import COMMITTEE_POLICY_VERSION
from backend.platform.db import Base
from backend.shared.domain import (
    CommitteeIssueStatus,
    CommitteeMemberRole,
    CommitteeReplacementMode,
    CommitteeReplacementScope,
    CommitteeReplacementStatus,
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    CommitteeStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import PARAGRAPH_MAX_CHARS
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_SCOPE_VALUES = _values(CommitteeRunScope)
_TRIGGER_VALUES = _values(CommitteeRunTrigger)
_RUN_STATUS_VALUES = _values(CommitteeRunStatus)
_COMMITTEE_STATUS_VALUES = _values(CommitteeStatus)
_ROLE_VALUES = _values(CommitteeMemberRole)
_ISSUE_STATUS_VALUES = _values(CommitteeIssueStatus)
_REPLACEMENT_STATUS_VALUES = _values(CommitteeReplacementStatus)
_REPLACEMENT_MODE_VALUES = _values(CommitteeReplacementMode)
_REPLACEMENT_SCOPE_VALUES = _values(CommitteeReplacementScope)
_ACTIVE_COMMITTEE = f"status = '{CommitteeStatus.ACTIVE.value}'"


class CommitteeRun(Base):
    """One call-scoped committee planning run."""

    __tablename__ = "committee_run"
    __table_args__ = (
        CheckConstraint(f"scope IN ({_SCOPE_VALUES})", name="ck_committee_run_scope"),
        CheckConstraint(f"trigger IN ({_TRIGGER_VALUES})", name="ck_committee_run_trigger"),
        CheckConstraint(f"status IN ({_RUN_STATUS_VALUES})", name="ck_committee_run_status"),
        CheckConstraint("version >= 1", name="ck_committee_run_version"),
        Index("ix_committee_run_call_id", "call_id"),
        Index("ix_committee_run_term_id", "term_id"),
        Index("ix_committee_run_status", "status"),
        Index("ix_committee_run_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    call_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("defence_call.id", ondelete="RESTRICT"),
        nullable=False,
    )
    term_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("term.id", ondelete="RESTRICT"),
        nullable=False,
    )
    scope: Mapped[str] = mapped_column(String(24), nullable=False)
    trigger: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    policy_version: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default=COMMITTEE_POLICY_VERSION,
    )
    parameters_json: Mapped[str] = mapped_column(Text(), nullable=False, default="{}")
    service_snapshot_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    availability_snapshot_json: Mapped[str] = mapped_column(
        Text(),
        nullable=False,
        default="[]",
    )
    diagnostics_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    requested_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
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
        return f"CommitteeRun(call_id={self.call_id!r}, scope={self.scope!r})"


class Committee(Base):
    """One committee appointment for an attempt."""

    __tablename__ = "committee"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({_COMMITTEE_STATUS_VALUES})",
            name="ck_committee_status",
        ),
        CheckConstraint("version >= 1", name="ck_committee_version"),
        UniqueConstraint("run_id", "attempt_id", name="uq_committee_run_attempt"),
        Index("ix_committee_run_id", "run_id"),
        Index("ix_committee_attempt_id", "attempt_id"),
        Index("ix_committee_term_id", "term_id"),
        Index("ix_committee_call_id", "call_id"),
        Index("ix_committee_status", "status"),
        Index("ix_committee_reused_from_committee_id", "reused_from_committee_id"),
        Index("ix_committee_superseded_by_id", "superseded_by_id"),
        Index(
            "uq_committee_active_attempt",
            "attempt_id",
            unique=True,
            sqlite_where=text(_ACTIVE_COMMITTEE),
            postgresql_where=text(_ACTIVE_COMMITTEE),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    run_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("committee_run.id", ondelete="RESTRICT"),
        nullable=False,
    )
    attempt_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_attempt.id", ondelete="RESTRICT"),
        nullable=False,
    )
    term_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("term.id", ondelete="RESTRICT"),
        nullable=False,
    )
    call_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("defence_call.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=CommitteeStatus.ACTIVE.value,
    )
    policy_version: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default=COMMITTEE_POLICY_VERSION,
    )
    reused_from_committee_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("committee.id", ondelete="SET NULL"),
        nullable=True,
    )
    superseded_by_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("committee.id", ondelete="SET NULL"),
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
        return f"Committee(attempt_id={self.attempt_id!r}, status={self.status!r})"


class CommitteeMember(Base):
    """One teacher role and its eligibility snapshots inside a committee."""

    __tablename__ = "committee_member"
    __table_args__ = (
        CheckConstraint(f"role IN ({_ROLE_VALUES})", name="ck_committee_member_role"),
        CheckConstraint(
            "service_count_snapshot >= 0",
            name="ck_committee_member_service_count",
        ),
        CheckConstraint("version >= 1", name="ck_committee_member_version"),
        UniqueConstraint("committee_id", "role", name="uq_committee_member_role"),
        UniqueConstraint("committee_id", "teacher_id", name="uq_committee_member_teacher"),
        Index("ix_committee_member_committee_id", "committee_id"),
        Index("ix_committee_member_teacher_id", "teacher_id"),
        Index("ix_committee_member_role", "role"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    committee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("committee.id", ondelete="CASCADE"),
        nullable=False,
    )
    teacher_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(24), nullable=False)
    full_time_snapshot: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=True)
    area_ids_snapshot: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    degree_ids_snapshot: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    service_count_snapshot: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)
    weighted_load_snapshot: Mapped[Decimal] = mapped_column(
        Numeric(12, 6),
        nullable=False,
        default=Decimal("0"),
    )
    rule_trace_json: Mapped[str] = mapped_column(Text(), nullable=False, default="{}")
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
        return f"CommitteeMember(committee_id={self.committee_id!r}, role={self.role!r})"


class CommitteeIssue(Base):
    """One teacher-reported incompatibility with a committee or member."""

    __tablename__ = "committee_issue"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({_ISSUE_STATUS_VALUES})",
            name="ck_committee_issue_status",
        ),
        CheckConstraint(
            "reason IS NOT NULL AND length(trim(reason)) > 0 "
            f"AND length(reason) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_committee_issue_reason",
        ),
        CheckConstraint(
            f"decision_reason IS NULL OR length(decision_reason) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_committee_issue_decision_reason",
        ),
        CheckConstraint("version >= 1", name="ck_committee_issue_version"),
        Index("ix_committee_issue_committee_id", "committee_id"),
        Index("ix_committee_issue_committee_member_id", "committee_member_id"),
        Index("ix_committee_issue_teacher_id", "teacher_id"),
        Index("ix_committee_issue_status", "status"),
        Index("ix_committee_issue_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    committee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("committee.id", ondelete="RESTRICT"),
        nullable=False,
    )
    committee_member_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("committee_member.id", ondelete="SET NULL"),
        nullable=True,
    )
    teacher_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    decided_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    reason: Mapped[str] = mapped_column(Text(), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default=CommitteeIssueStatus.OPEN.value,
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
        return f"CommitteeIssue(committee_id={self.committee_id!r}, status={self.status!r})"


class CommitteeReplacement(Base):
    """One pre- or post-scheduling committee replacement request."""

    __tablename__ = "committee_replacement"
    __table_args__ = (
        CheckConstraint(
            f"mode IN ({_REPLACEMENT_MODE_VALUES})",
            name="ck_committee_replacement_mode",
        ),
        CheckConstraint(
            f"status IN ({_REPLACEMENT_STATUS_VALUES})",
            name="ck_committee_replacement_status",
        ),
        CheckConstraint(
            f"scope IN ({_REPLACEMENT_SCOPE_VALUES})",
            name="ck_committee_replacement_scope",
        ),
        CheckConstraint(
            f"length(trim(reason)) > 0 AND length(reason) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_committee_replacement_reason",
        ),
        CheckConstraint(
            f"decision_reason IS NULL OR length(decision_reason) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_committee_replacement_decision_reason",
        ),
        CheckConstraint("version >= 1", name="ck_committee_replacement_version"),
        Index("ix_committee_replacement_issue_id", "issue_id"),
        Index("ix_committee_replacement_old_committee_id", "old_committee_id"),
        Index("ix_committee_replacement_new_committee_id", "new_committee_id"),
        Index("ix_committee_replacement_old_appointment_id", "old_appointment_id"),
        Index("ix_committee_replacement_new_appointment_id", "new_appointment_id"),
        Index("ix_committee_replacement_run_id", "run_id"),
        Index("ix_committee_replacement_scope", "scope"),
        Index(
            "ix_committee_replacement_replaced_member_id",
            "replaced_committee_member_id",
        ),
        Index(
            "ix_committee_replacement_requested_teacher_id",
            "requested_teacher_id",
        ),
        Index("ix_committee_replacement_status", "status"),
        Index("ix_committee_replacement_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    issue_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("committee_issue.id", ondelete="RESTRICT"),
        nullable=True,
    )
    old_committee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("committee.id", ondelete="RESTRICT"),
        nullable=False,
    )
    new_committee_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("committee.id", ondelete="RESTRICT"),
        nullable=True,
    )
    old_appointment_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("defence_appointment.id", ondelete="SET NULL"),
        nullable=True,
    )
    new_appointment_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("defence_appointment.id", ondelete="SET NULL"),
        nullable=True,
    )
    run_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("committee_run.id", ondelete="RESTRICT"),
        nullable=True,
    )
    mode: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=CommitteeReplacementMode.PRE_SCHEDULING.value,
    )
    scope: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default=CommitteeReplacementScope.SINGLE_MEMBER.value,
    )
    replaced_committee_member_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("committee_member.id", ondelete="SET NULL"),
        nullable=True,
    )
    requested_teacher_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=CommitteeReplacementStatus.PENDING.value,
    )
    reason: Mapped[str] = mapped_column(Text(), nullable=False)
    decision_reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    requested_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    completed_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    revalidation_json: Mapped[str] = mapped_column(Text(), nullable=False, default="{}")
    diagnostics_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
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
        return (
            "CommitteeReplacement("
            f"old_committee_id={self.old_committee_id!r}, status={self.status!r})"
        )
