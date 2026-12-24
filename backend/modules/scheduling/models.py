"""Persistence models for scheduling runs and defence appointments."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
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

from backend.modules.scheduling.policy import (
    SCHEDULING_MAX_ATTEMPTS,
    SCHEDULING_POLICY_VERSION,
)
from backend.platform.db import Base
from backend.shared.domain import (
    DefenceAppointmentSource,
    DefenceAppointmentState,
    SchedulingRunScope,
    SchedulingRunStatus,
    SchedulingRunTrigger,
    SchedulingSolverStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import PAGE_MAX_CHARS, PARAGRAPH_MAX_CHARS
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_SCOPE_VALUES = _values(SchedulingRunScope)
_TRIGGER_VALUES = _values(SchedulingRunTrigger)
_RUN_STATUS_VALUES = _values(SchedulingRunStatus)
_SOLVER_STATUS_VALUES = _values(SchedulingSolverStatus)
_APPOINTMENT_STATE_VALUES = _values(DefenceAppointmentState)
_APPOINTMENT_SOURCE_VALUES = _values(DefenceAppointmentSource)
_ACTIVE_RUN = (
    f"status IN ('{SchedulingRunStatus.PENDING.value}', '{SchedulingRunStatus.RUNNING.value}')"
)
_ACTIVE_APPOINTMENT = (
    f"state IN ('{DefenceAppointmentState.PROVISIONAL.value}', "
    f"'{DefenceAppointmentState.CONFIRMED.value}')"
)


class SchedulingRun(Base):
    """One asynchronous scheduling run for a defence call."""

    __tablename__ = "scheduling_run"
    __table_args__ = (
        CheckConstraint(f"scope IN ({_SCOPE_VALUES})", name="ck_scheduling_run_scope"),
        CheckConstraint(f"trigger IN ({_TRIGGER_VALUES})", name="ck_scheduling_run_trigger"),
        CheckConstraint(f"status IN ({_RUN_STATUS_VALUES})", name="ck_scheduling_run_status"),
        CheckConstraint(
            f"solver_status IS NULL OR solver_status IN ({_SOLVER_STATUS_VALUES})",
            name="ck_scheduling_run_solver_status",
        ),
        CheckConstraint("target_count >= 0", name="ck_scheduling_run_target_count"),
        CheckConstraint("assigned_count >= 0", name="ck_scheduling_run_assigned_count"),
        CheckConstraint(
            f"error_message IS NULL OR length(error_message) <= {PAGE_MAX_CHARS}",
            name="ck_scheduling_run_error_message",
        ),
        CheckConstraint("created_count >= 0", name="ck_scheduling_run_created_count"),
        CheckConstraint("changed_count >= 0", name="ck_scheduling_run_changed_count"),
        CheckConstraint("diagnostic_count >= 0", name="ck_scheduling_run_diagnostic_count"),
        CheckConstraint("attempts >= 0", name="ck_scheduling_run_attempts"),
        CheckConstraint("max_attempts >= 1", name="ck_scheduling_run_max_attempts"),
        CheckConstraint("version >= 1", name="ck_scheduling_run_version"),
        Index("ix_scheduling_run_call_id", "call_id"),
        Index("ix_scheduling_run_term_id", "term_id"),
        Index("ix_scheduling_run_status", "status"),
        Index("ix_scheduling_run_created_at", "created_at"),
        Index(
            "uq_scheduling_run_active_call",
            "call_id",
            unique=True,
            sqlite_where=text(_ACTIVE_RUN),
            postgresql_where=text(_ACTIVE_RUN),
        ),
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
    solver_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    policy_version: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default=SCHEDULING_POLICY_VERSION,
    )
    parameters_json: Mapped[str] = mapped_column(Text(), nullable=False, default="{}")
    targets_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    slot_snapshot_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    room_snapshot_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    blackout_snapshot_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    availability_snapshot_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    fixed_appointments_snapshot_json: Mapped[str] = mapped_column(
        Text(),
        nullable=False,
        default="[]",
    )
    plan_snapshot_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    diagnostics_json: Mapped[str] = mapped_column(Text(), nullable=False, default="[]")
    target_count: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)
    assigned_count: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)
    created_count: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)
    changed_count: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)
    diagnostic_count: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)
    objective_value: Mapped[int | None] = mapped_column(BigInteger(), nullable=True)
    input_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    requested_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    claimed_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    lease_expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    available_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    attempts: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(
        Integer(),
        nullable=False,
        default=SCHEDULING_MAX_ATTEMPTS,
    )
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text(), nullable=True)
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
        return f"SchedulingRun(call_id={self.call_id!r}, status={self.status!r})"


class DefenceAppointment(Base):
    """One provisional, firm, or historical defence appointment."""

    __tablename__ = "defence_appointment"
    __table_args__ = (
        CheckConstraint(
            f"state IN ({_APPOINTMENT_STATE_VALUES})",
            name="ck_defence_appointment_state",
        ),
        CheckConstraint(
            f"source IN ({_APPOINTMENT_SOURCE_VALUES})",
            name="ck_defence_appointment_source",
        ),
        CheckConstraint(
            f"cancel_reason IS NULL OR length(cancel_reason) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_defence_appointment_cancel_reason",
        ),
        CheckConstraint("version >= 1", name="ck_defence_appointment_version"),
        Index("ix_defence_appointment_attempt_id", "attempt_id"),
        Index("ix_defence_appointment_committee_id", "committee_id"),
        Index("ix_defence_appointment_call_id", "call_id"),
        Index("ix_defence_appointment_slot_id", "slot_id"),
        Index("ix_defence_appointment_room_id", "room_id"),
        Index("ix_defence_appointment_run_id", "run_id"),
        Index("ix_defence_appointment_state", "state"),
        Index("ix_defence_appointment_superseded_by_id", "superseded_by_id"),
        Index(
            "uq_defence_appointment_active_attempt",
            "attempt_id",
            unique=True,
            sqlite_where=text(_ACTIVE_APPOINTMENT),
            postgresql_where=text(_ACTIVE_APPOINTMENT),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    attempt_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_attempt.id", ondelete="RESTRICT"),
        nullable=False,
    )
    committee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("committee.id", ondelete="RESTRICT"),
        nullable=False,
    )
    call_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("defence_call.id", ondelete="RESTRICT"),
        nullable=False,
    )
    slot_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("defence_slot.id", ondelete="RESTRICT"),
        nullable=False,
    )
    room_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("room.id", ondelete="RESTRICT"),
        nullable=False,
    )
    run_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("scheduling_run.id", ondelete="SET NULL"),
        nullable=True,
    )
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    source: Mapped[str] = mapped_column(String(24), nullable=False)
    pinned: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=False)
    confirmed_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    cancelled_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    cancel_reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    superseded_by_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("defence_appointment.id", ondelete="SET NULL"),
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
        return f"DefenceAppointment(attempt_id={self.attempt_id!r}, state={self.state!r})"


class DefenceCalendarEvent(Base):
    """Stable per-defence identity and monotonic calendar revision."""

    __tablename__ = "defence_calendar_event"
    __table_args__ = (
        CheckConstraint("revision >= 1", name="ck_defence_calendar_event_revision"),
        UniqueConstraint("attempt_id", name="uq_defence_calendar_event_attempt"),
        UniqueConstraint("event_key", name="uq_defence_calendar_event_key"),
        Index("ix_defence_calendar_event_modified", "last_modified_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    attempt_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_attempt.id", ondelete="RESTRICT"),
        nullable=False,
    )
    event_key: Mapped[str] = mapped_column(String(64), nullable=False)
    revision: Mapped[int] = mapped_column(Integer(), nullable=False, default=1)
    last_modified_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    def __repr__(self) -> str:
        return f"DefenceCalendarEvent(attempt_id={self.attempt_id!r}, revision={self.revision!r})"


class DefenceCalendarParticipant(Base):
    """Teacher participation and bounded removal tombstone for one calendar event."""

    __tablename__ = "defence_calendar_participant"
    __table_args__ = (
        CheckConstraint(
            "removed_revision IS NULL OR removed_revision >= 1",
            name="ck_defence_calendar_participant_removed_revision",
        ),
        CheckConstraint(
            "(removed_at IS NULL AND removed_revision IS NULL) OR "
            "(removed_at IS NOT NULL AND removed_revision IS NOT NULL)",
            name="ck_defence_calendar_participant_removal",
        ),
        UniqueConstraint(
            "event_id",
            "teacher_id",
            name="uq_defence_calendar_participant_teacher",
        ),
        Index("ix_defence_calendar_participant_teacher", "teacher_id"),
        Index("ix_defence_calendar_participant_removed_at", "removed_at"),
        Index(
            "ix_defence_calendar_participant_last_appointment",
            "last_appointment_id",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    event_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("defence_calendar_event.id", ondelete="CASCADE"),
        nullable=False,
    )
    teacher_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
        nullable=False,
    )
    last_appointment_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("defence_appointment.id", ondelete="SET NULL"),
        nullable=True,
    )
    removed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    removed_revision: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    def __repr__(self) -> str:
        return (
            "DefenceCalendarParticipant("
            f"event_id={self.event_id!r}, teacher_id={self.teacher_id!r})"
        )
