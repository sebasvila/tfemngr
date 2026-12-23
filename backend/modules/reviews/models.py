"""Persistence models for checks, evaluation schemes, advisor reviews, and exceptions."""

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

from backend.modules.reviews.limits import (
    CHECK_NOTES_MAX_CHARS,
    EXCEPTIONAL_REASON_MAX_CHARS,
    PRIVATE_NOTICE_MAX_CHARS,
)
from backend.platform.db import Base
from backend.shared.domain import (
    CheckOutcome,
    EvaluationSchemeStatus,
    EvaluationStatus,
    ExceptionalApprovalReasonCategory,
    ReviewRecordingMode,
    RubricKind,
    SubmissionCheckType,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import LINE_MAX_CHARS, PARAGRAPH_MAX_CHARS
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_SCHEME_STATUS_VALUES = _values(EvaluationSchemeStatus)
_RUBRIC_KIND_VALUES = _values(RubricKind)
_CHECK_TYPE_VALUES = _values(SubmissionCheckType)
_CHECK_OUTCOME_VALUES = _values(CheckOutcome)
_RECORDING_MODE_VALUES = _values(ReviewRecordingMode)
_EVALUATION_STATUS_VALUES = _values(EvaluationStatus)
_EXCEPTION_REASON_VALUES = _values(ExceptionalApprovalReasonCategory)
_PREVIOUS_ATTEMPT_STATUSES = "'UNDER_REVIEW', 'EXPIRED'"
_ACTIVE_SCHEME_SQL = f"status = '{EvaluationSchemeStatus.ACTIVE.value}'"


class EvaluationScheme(Base):
    """A versioned evaluation scheme for one degree level."""

    __tablename__ = "evaluation_scheme"
    __table_args__ = (
        UniqueConstraint(
            "level",
            "version_number",
            name="uq_evaluation_scheme_level_version",
        ),
        CheckConstraint(
            f"status IN ({_SCHEME_STATUS_VALUES})",
            name="ck_evaluation_scheme_status",
        ),
        CheckConstraint(
            "(status = 'DRAFT' AND activated_at IS NULL AND retired_at IS NULL) OR "
            "(status = 'ACTIVE' AND activated_at IS NOT NULL AND retired_at IS NULL) OR "
            "(status = 'RETIRED' AND activated_at IS NOT NULL AND retired_at IS NOT NULL)",
            name="ck_evaluation_scheme_status_times",
        ),
        CheckConstraint(
            "version_number >= 1",
            name="ck_evaluation_scheme_version_number",
        ),
        CheckConstraint("version >= 1", name="ck_evaluation_scheme_version"),
        CheckConstraint(
            "advisor_weight_percent IS NULL OR (advisor_weight_percent BETWEEN 0 AND 100)",
            name="ck_evaluation_scheme_advisor_weight",
        ),
        CheckConstraint(
            "committee_weight_percent IS NULL OR (committee_weight_percent BETWEEN 0 AND 100)",
            name="ck_evaluation_scheme_committee_weight",
        ),
        CheckConstraint(
            "honors_threshold IS NULL OR (honors_threshold >= 0 AND honors_threshold <= 10)",
            name="ck_evaluation_scheme_honors_threshold",
        ),
        CheckConstraint(
            "rounding_rule IS NULL OR rounding_rule IN ('HALF_UP', 'HALF_EVEN')",
            name="ck_evaluation_scheme_rounding_rule",
        ),
        Index(
            "uq_evaluation_scheme_active_level",
            "level",
            unique=True,
            sqlite_where=text(_ACTIVE_SCHEME_SQL),
            postgresql_where=text(_ACTIVE_SCHEME_SQL),
        ),
        Index("ix_evaluation_scheme_level", "level"),
        Index("ix_evaluation_scheme_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    level: Mapped[str] = mapped_column(String(24), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer(), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=EvaluationSchemeStatus.DRAFT.value,
    )
    advisor_weight_percent: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    committee_weight_percent: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    honors_threshold: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    rounding_rule: Mapped[str | None] = mapped_column(String(16), nullable=True)
    version: Mapped[int] = mapped_column(Integer(), nullable=False, default=1)
    created_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    activated_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    retired_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
    activated_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    retired_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self) -> str:
        return (
            f"EvaluationScheme(level={self.level!r}, version_number={self.version_number!r}, "
            f"status={self.status!r})"
        )


class Rubric(Base):
    """A named rubric belonging to one evaluation scheme version."""

    __tablename__ = "rubric"
    __table_args__ = (
        UniqueConstraint(
            "evaluation_scheme_id",
            "kind",
            name="uq_rubric_scheme_kind",
        ),
        CheckConstraint(f"kind IN ({_RUBRIC_KIND_VALUES})", name="ck_rubric_kind"),
        CheckConstraint("version >= 1", name="ck_rubric_version"),
        Index("ix_rubric_evaluation_scheme_id", "evaluation_scheme_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    evaluation_scheme_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("evaluation_scheme.id", ondelete="RESTRICT"),
        nullable=False,
    )
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    title: Mapped[str] = mapped_column(String(LINE_MAX_CHARS), nullable=False)
    version: Mapped[int] = mapped_column(Integer(), nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}


class RubricDimension(Base):
    """One weighted dimension of an advisor or committee rubric."""

    __tablename__ = "rubric_dimension"
    __table_args__ = (
        UniqueConstraint(
            "rubric_id",
            "position",
            name="uq_rubric_dimension_position",
        ),
        CheckConstraint("position >= 1", name="ck_rubric_dimension_position"),
        CheckConstraint(
            "weight_percent BETWEEN 1 AND 100",
            name="ck_rubric_dimension_weight",
        ),
        CheckConstraint(
            f"length(description) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_rubric_dimension_description",
        ),
        Index("ix_rubric_dimension_rubric_id", "rubric_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    rubric_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("rubric.id", ondelete="RESTRICT"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer(), nullable=False)
    title: Mapped[str] = mapped_column(String(LINE_MAX_CHARS), nullable=False)
    description: Mapped[str] = mapped_column(Text(), nullable=False)
    weight_percent: Mapped[int] = mapped_column(Integer(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )


class ExceptionalApproval(Base):
    """Immutable record of a VICEDEAN exceptional approval decision."""

    __tablename__ = "exceptional_approval"
    __table_args__ = (
        UniqueConstraint("attempt_id", name="uq_exceptional_approval_attempt"),
        UniqueConstraint(
            "submission_version_id",
            name="uq_exceptional_approval_version",
        ),
        CheckConstraint(
            f"reason_category IN ({_EXCEPTION_REASON_VALUES})",
            name="ck_exceptional_approval_reason_category",
        ),
        CheckConstraint(
            f"length(trim(reason)) > 0 AND length(reason) <= {EXCEPTIONAL_REASON_MAX_CHARS}",
            name="ck_exceptional_approval_reason",
        ),
        CheckConstraint(
            f"previous_attempt_status IN ({_PREVIOUS_ATTEMPT_STATUSES})",
            name="ck_exceptional_approval_previous_status",
        ),
        Index("ix_exceptional_approval_attempt_id", "attempt_id"),
        Index(
            "ix_exceptional_approval_submission_version_id",
            "submission_version_id",
        ),
        Index("ix_exceptional_approval_approved_at", "approved_at"),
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
    approved_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    original_approver_teacher_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="SET NULL"),
        nullable=True,
    )
    reason_category: Mapped[str] = mapped_column(String(40), nullable=False)
    reason: Mapped[str] = mapped_column(Text(), nullable=False)
    previous_attempt_status: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_additional_call_eligible_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(),
        nullable=True,
    )
    submission_deadline: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    deadline_override: Mapped[bool] = mapped_column(Boolean(), nullable=False)
    approved_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)


class CheckResult(Base):
    """Approver declaration for one mandatory plagiarism or format check."""

    __tablename__ = "check_result"
    __table_args__ = (
        UniqueConstraint(
            "submission_version_id",
            "check_type",
            name="uq_check_result_version_type",
        ),
        CheckConstraint(
            f"check_type IN ({_CHECK_TYPE_VALUES})",
            name="ck_check_result_type",
        ),
        CheckConstraint(
            f"outcome IN ({_CHECK_OUTCOME_VALUES})",
            name="ck_check_result_outcome",
        ),
        CheckConstraint(
            "(check_type = 'PLAGIARISM' AND outcome = 'NO_ISSUE') OR "
            "(check_type = 'FORMAT' AND outcome = 'PASSED')",
            name="ck_check_result_type_outcome",
        ),
        CheckConstraint(
            f"notes IS NULL OR length(notes) <= {CHECK_NOTES_MAX_CHARS}",
            name="ck_check_result_notes",
        ),
        CheckConstraint(
            f"recording_mode IN ({_RECORDING_MODE_VALUES})",
            name="ck_check_result_recording_mode",
        ),
        CheckConstraint(
            "recording_mode <> 'EXCEPTIONAL' OR exceptional_approval_id IS NOT NULL",
            name="ck_check_result_exception",
        ),
        CheckConstraint("version >= 1", name="ck_check_result_version"),
        Index("ix_check_result_submission_version_id", "submission_version_id"),
        Index("ix_check_result_exceptional_approval_id", "exceptional_approval_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    submission_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("submission_version.id", ondelete="RESTRICT"),
        nullable=False,
    )
    check_type: Mapped[str] = mapped_column(String(24), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text(), nullable=True)
    recorded_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    recorded_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    recording_mode: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=ReviewRecordingMode.NORMAL.value,
    )
    exceptional_approval_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("exceptional_approval.id", ondelete="RESTRICT"),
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


class Evaluation(Base):
    """Advisor/approver rubric evaluation for one submission version."""

    __tablename__ = "evaluation"
    __table_args__ = (
        UniqueConstraint(
            "submission_version_id",
            name="uq_evaluation_submission_version",
        ),
        CheckConstraint(
            f"status IN ({_EVALUATION_STATUS_VALUES})",
            name="ck_evaluation_status",
        ),
        CheckConstraint(
            "computed_score_hundredths IS NULL OR (computed_score_hundredths BETWEEN 0 AND 1000)",
            name="ck_evaluation_computed_score",
        ),
        CheckConstraint(
            "status = 'DRAFT' OR computed_score_hundredths IS NOT NULL",
            name="ck_evaluation_completed_score",
        ),
        CheckConstraint(
            "status = 'DRAFT' OR completed_at IS NOT NULL",
            name="ck_evaluation_completed_at",
        ),
        CheckConstraint(
            "status <> 'FROZEN' OR (snapshot_json IS NOT NULL AND frozen_at IS NOT NULL)",
            name="ck_evaluation_frozen_snapshot",
        ),
        CheckConstraint("version >= 1", name="ck_evaluation_version"),
        Index("ix_evaluation_evaluation_scheme_id", "evaluation_scheme_id"),
        Index("ix_evaluation_rubric_id", "rubric_id"),
        Index("ix_evaluation_status", "status"),
        Index("ix_evaluation_exceptional_approval_id", "exceptional_approval_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    submission_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("submission_version.id", ondelete="RESTRICT"),
        nullable=False,
    )
    evaluation_scheme_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("evaluation_scheme.id", ondelete="RESTRICT"),
        nullable=False,
    )
    rubric_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("rubric.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=EvaluationStatus.DRAFT.value,
    )
    scores_json: Mapped[str] = mapped_column(Text(), nullable=False, default="{}")
    computed_score_hundredths: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    snapshot_json: Mapped[str | None] = mapped_column(Text(), nullable=True)
    created_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    completed_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    frozen_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    exceptional_approval_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("exceptional_approval.id", ondelete="RESTRICT"),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    frozen_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    version: Mapped[int] = mapped_column(Integer(), nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}


class PrivateApproverNotice(Base):
    """Optional private notice from the approver to the committee."""

    __tablename__ = "private_approver_notice"
    __table_args__ = (
        UniqueConstraint(
            "submission_version_id",
            name="uq_private_approver_notice_version",
        ),
        CheckConstraint(
            f"length(content) BETWEEN 1 AND {PRIVATE_NOTICE_MAX_CHARS}",
            name="ck_private_approver_notice_content",
        ),
        CheckConstraint(
            f"recording_mode IN ({_RECORDING_MODE_VALUES})",
            name="ck_private_approver_notice_recording_mode",
        ),
        CheckConstraint(
            "recording_mode <> 'EXCEPTIONAL' OR exceptional_approval_id IS NOT NULL",
            name="ck_private_approver_notice_exception",
        ),
        CheckConstraint("version >= 1", name="ck_private_approver_notice_version"),
        Index(
            "ix_private_approver_notice_submission_version_id",
            "submission_version_id",
        ),
        Index(
            "ix_private_approver_notice_exceptional_approval_id",
            "exceptional_approval_id",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    submission_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("submission_version.id", ondelete="RESTRICT"),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(Text(), nullable=False)
    created_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    recording_mode: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=ReviewRecordingMode.NORMAL.value,
    )
    exceptional_approval_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("exceptional_approval.id", ondelete="RESTRICT"),
        nullable=True,
    )
    frozen_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    frozen_by_user_id: Mapped[str | None] = mapped_column(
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


__all__ = [
    "CheckResult",
    "Evaluation",
    "EvaluationScheme",
    "ExceptionalApproval",
    "PrivateApproverNotice",
    "Rubric",
    "RubricDimension",
]
