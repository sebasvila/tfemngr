"""Persistence models for eligibility decisions, attempts, and term outcomes."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.platform.db import Base
from backend.shared.domain import (
    EligibilityResult,
    EligibilitySource,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import PARAGRAPH_MAX_CHARS
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_RESULT_VALUES = _values(EligibilityResult)
_SOURCE_VALUES = _values(EligibilitySource)
_ATTEMPT_STATUS_VALUES = _values(ThesisAttemptStatus)
_ATTEMPT_SOURCE_VALUES = _values(ThesisAttemptEnrolmentSource)
_TERM_OUTCOME_VALUES = _values(ThesisTermOutcomeStatus)
_TERM_ENROLMENT_STATUS_VALUES = _values(TermEnrolmentStatus)

ACTIVE_ATTEMPT_STATUSES: tuple[str, ...] = (
    ThesisAttemptStatus.ENROLLED.value,
    ThesisAttemptStatus.UNDER_REVIEW.value,
    ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value,
    ThesisAttemptStatus.DEFENDED.value,
)
TERMINAL_ATTEMPT_STATUSES: tuple[str, ...] = (
    ThesisAttemptStatus.EXPIRED.value,
    ThesisAttemptStatus.CLOSED.value,
    ThesisAttemptStatus.CANCELLED.value,
)
_ACTIVE_ATTEMPT_SQL = ", ".join(f"'{status}'" for status in ACTIVE_ATTEMPT_STATUSES)
_ACTIVE_TERM_ENROLMENT_SQL = f"status = '{TermEnrolmentStatus.ACTIVE.value}'"


class EligibilityDecision(Base):
    """Standing official Registrar's Office eligibility result for a thesis."""

    __tablename__ = "eligibility_decision"
    __table_args__ = (
        UniqueConstraint(
            "external_reference",
            name="uq_eligibility_decision_external_reference",
        ),
        CheckConstraint(
            f"result IN ({_RESULT_VALUES})",
            name="ck_eligibility_decision_result",
        ),
        CheckConstraint(
            f"source IN ({_SOURCE_VALUES})",
            name="ck_eligibility_decision_source",
        ),
        CheckConstraint(
            f"reason_text IS NULL OR length(reason_text) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_eligibility_decision_reason_text",
        ),
        CheckConstraint(
            f"correction_reason IS NULL OR length(correction_reason) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_eligibility_decision_correction_reason",
        ),
        CheckConstraint("version >= 1", name="ck_eligibility_decision_version"),
        Index("ix_eligibility_decision_thesis_id", "thesis_id"),
        Index("ix_eligibility_decision_student_id", "student_id"),
        Index("ix_eligibility_decision_result", "result"),
        Index("ix_eligibility_decision_superseded_by_id", "superseded_by_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    thesis_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=False,
    )
    student_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
    )
    result: Mapped[str] = mapped_column(String(16), nullable=False)
    source: Mapped[str] = mapped_column(String(48), nullable=False)
    reason_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reason_text: Mapped[str | None] = mapped_column(Text(), nullable=True)
    external_reference: Mapped[str] = mapped_column(String(80), nullable=False)
    decided_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    notified_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("registrar_event.id", ondelete="SET NULL"),
        nullable=True,
    )
    reconciliation_event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("registrar_event.id", ondelete="SET NULL"),
        nullable=True,
    )
    superseded_by_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("eligibility_decision.id", ondelete="SET NULL"),
        nullable=True,
    )
    correction_reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    student_visible: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=True)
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
        return f"EligibilityDecision(thesis_id={self.thesis_id!r}, result={self.result!r})"


class TermEnrolment(Base):
    """Student–thesis–term enrolment aggregate owning call-level attempts."""

    __tablename__ = "term_enrolment"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({_TERM_ENROLMENT_STATUS_VALUES})",
            name="ck_term_enrolment_status",
        ),
        CheckConstraint("version >= 1", name="ck_term_enrolment_version"),
        Index("ix_term_enrolment_student_id", "student_id"),
        Index("ix_term_enrolment_thesis_id", "thesis_id"),
        Index("ix_term_enrolment_term_id", "term_id"),
        Index("ix_term_enrolment_status", "status"),
        Index("ix_term_enrolment_replaced_by_id", "replaced_by_enrolment_id"),
        Index(
            "uq_term_enrolment_active_student",
            "student_id",
            unique=True,
            sqlite_where=text(_ACTIVE_TERM_ENROLMENT_SQL),
            postgresql_where=text(_ACTIVE_TERM_ENROLMENT_SQL),
        ),
        Index(
            "uq_term_enrolment_replaced_from",
            "replaced_from_enrolment_id",
            unique=True,
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    student_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
    )
    thesis_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=False,
    )
    term_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("term.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default=TermEnrolmentStatus.ACTIVE.value,
    )
    terminal_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    terminal_reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    replaced_from_enrolment_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("term_enrolment.id", ondelete="RESTRICT"),
        nullable=True,
    )
    replaced_by_enrolment_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("term_enrolment.id", ondelete="RESTRICT"),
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
        return (
            f"TermEnrolment(student_id={self.student_id!r}, thesis_id={self.thesis_id!r}, "
            f"term_id={self.term_id!r}, status={self.status!r})"
        )


class ThesisAttempt(Base):
    """One enrolment and defence cycle for a thesis, term, and call."""

    __tablename__ = "thesis_attempt"
    __table_args__ = (
        UniqueConstraint(
            "thesis_id",
            "term_id",
            "call_id",
            name="uq_thesis_attempt_thesis_term_call",
        ),
        CheckConstraint(
            f"status IN ({_ATTEMPT_STATUS_VALUES})",
            name="ck_thesis_attempt_status",
        ),
        CheckConstraint(
            f"enrolment_source IN ({_ATTEMPT_SOURCE_VALUES})",
            name="ck_thesis_attempt_enrolment_source",
        ),
        CheckConstraint(
            f"late_reason IS NULL OR length(late_reason) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_thesis_attempt_late_reason",
        ),
        CheckConstraint(
            f"cancellation_reason IS NULL OR length(cancellation_reason) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_thesis_attempt_cancellation_reason",
        ),
        CheckConstraint("version >= 1", name="ck_thesis_attempt_version"),
        Index("ix_thesis_attempt_thesis_id", "thesis_id"),
        Index("ix_thesis_attempt_student_id", "student_id"),
        Index("ix_thesis_attempt_term_id", "term_id"),
        Index("ix_thesis_attempt_call_id", "call_id"),
        Index("ix_thesis_attempt_term_enrolment_id", "term_enrolment_id"),
        Index("ix_thesis_attempt_status", "status"),
        Index(
            "uq_thesis_attempt_active",
            "thesis_id",
            "term_id",
            unique=True,
            sqlite_where=text(f"status IN ({_ACTIVE_ATTEMPT_SQL})"),
            postgresql_where=text(f"status IN ({_ACTIVE_ATTEMPT_SQL})"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    term_enrolment_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("term_enrolment.id", ondelete="RESTRICT"),
        nullable=False,
    )
    thesis_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=False,
    )
    student_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("student.id", ondelete="RESTRICT"),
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
        String(32),
        nullable=False,
        default=ThesisAttemptStatus.ENROLLED.value,
    )
    academic_record_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    enrolment_source: Mapped[str] = mapped_column(String(24), nullable=False)
    enrolment_confirmed_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    registrar_event_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("registrar_event.id", ondelete="RESTRICT"),
        nullable=False,
    )
    late_reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    late_confirmation_reference: Mapped[str | None] = mapped_column(String(80), nullable=True)
    additional_call_eligible_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(),
        nullable=True,
    )
    cancellation_reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    expired_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    expiry_reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    defended_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    close_reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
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
            f"ThesisAttempt(thesis_id={self.thesis_id!r}, term_id={self.term_id!r}, "
            f"call_id={self.call_id!r}, status={self.status!r})"
        )


class ThesisTermOutcome(Base):
    """Term-level academic outcome for one thesis and term."""

    __tablename__ = "thesis_term_outcome"
    __table_args__ = (
        UniqueConstraint("thesis_id", "term_id", name="uq_thesis_term_outcome_scope"),
        CheckConstraint(
            f"status IN ({_TERM_OUTCOME_VALUES})",
            name="ck_thesis_term_outcome_status",
        ),
        CheckConstraint("version >= 1", name="ck_thesis_term_outcome_version"),
        Index("ix_thesis_term_outcome_thesis_id", "thesis_id"),
        Index("ix_thesis_term_outcome_term_id", "term_id"),
        Index("ix_thesis_term_outcome_term_enrolment_id", "term_enrolment_id"),
        Index("ix_thesis_term_outcome_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    thesis_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=False,
    )
    term_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("term.id", ondelete="RESTRICT"),
        nullable=False,
    )
    term_enrolment_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("term_enrolment.id", ondelete="RESTRICT"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=ThesisTermOutcomeStatus.PENDING.value,
    )
    reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    source_event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("registrar_event.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_attempt_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("thesis_attempt.id", ondelete="SET NULL"),
        nullable=True,
    )
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    actor_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    notification_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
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
            f"ThesisTermOutcome(thesis_id={self.thesis_id!r}, term_id={self.term_id!r}, "
            f"status={self.status!r})"
        )
