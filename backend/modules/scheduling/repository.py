"""Persistence helpers for scheduling runs and defence appointments."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from backend.modules.committees.models import CommitteeMember
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.reference.models import (
    DefenceSlot,
    Room,
    RoomBlackout,
)
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.scheduling.policy import SCHEDULABLE_ATTEMPT_STATUSES
from backend.modules.theses.models import ThesisSupervisor
from backend.shared.domain import DefenceAppointmentState, RecordStatus, SchedulingRunStatus

_ACTIVE_RUN_STATUSES = (
    SchedulingRunStatus.PENDING.value,
    SchedulingRunStatus.RUNNING.value,
)
_ACTIVE_APPOINTMENT_STATES = (
    DefenceAppointmentState.PROVISIONAL.value,
    DefenceAppointmentState.CONFIRMED.value,
)


def get_run(session: Session, run_id: str) -> SchedulingRun | None:
    return session.get(SchedulingRun, run_id)


def active_run_for_call(session: Session, call_id: str) -> SchedulingRun | None:
    return session.scalar(
        select(SchedulingRun).where(
            SchedulingRun.call_id == call_id,
            SchedulingRun.status.in_(_ACTIVE_RUN_STATUSES),
        )
    )


def get_appointment(session: Session, appointment_id: str) -> DefenceAppointment | None:
    return session.get(DefenceAppointment, appointment_id)


def active_appointment_for_attempt(
    session: Session,
    attempt_id: str,
) -> DefenceAppointment | None:
    return session.scalar(
        select(DefenceAppointment).where(
            DefenceAppointment.attempt_id == attempt_id,
            DefenceAppointment.state.in_(_ACTIVE_APPOINTMENT_STATES),
        )
    )


def latest_appointments_for_attempts(
    session: Session,
    attempt_ids: list[str],
) -> dict[str, DefenceAppointment]:
    """Return the latest appointment row for each attempt in the list."""

    if not attempt_ids:
        return {}
    rows = session.scalars(
        select(DefenceAppointment)
        .where(DefenceAppointment.attempt_id.in_(attempt_ids))
        .order_by(
            DefenceAppointment.attempt_id,
            DefenceAppointment.created_at,
            DefenceAppointment.id,
        )
    ).all()
    latest: dict[str, DefenceAppointment] = {}
    for row in rows:
        latest[row.attempt_id] = row
    return latest


def schedulable_attempts_for_call(
    session: Session,
    call_id: str,
) -> list[ThesisAttempt]:
    return list(
        session.scalars(
            select(ThesisAttempt)
            .where(
                ThesisAttempt.call_id == call_id,
                ThesisAttempt.status.in_(SCHEDULABLE_ATTEMPT_STATUSES),
            )
            .order_by(ThesisAttempt.created_at, ThesisAttempt.id)
        ).all()
    )


def list_active_rooms(session: Session) -> list[Room]:
    return list(
        session.scalars(
            select(Room)
            .where(Room.status == RecordStatus.ACTIVE.value)
            .order_by(Room.code, Room.id)
        ).all()
    )


def list_slots_for_call(session: Session, call_id: str) -> list[DefenceSlot]:
    return list(
        session.scalars(
            select(DefenceSlot)
            .where(DefenceSlot.call_id == call_id)
            .order_by(DefenceSlot.slot_date, DefenceSlot.start_time, DefenceSlot.id)
        ).all()
    )


def list_blackouts_for_call(session: Session, call_id: str) -> list[RoomBlackout]:
    return list(
        session.scalars(
            select(RoomBlackout)
            .where(RoomBlackout.call_id == call_id)
            .order_by(RoomBlackout.room_id, RoomBlackout.slot_id)
        ).all()
    )


def _appointment_conditions(
    *,
    call_id: str,
    states: tuple[str, ...] | None,
    slot_date: date | None,
    room_id: str | None,
    teacher_id: str | None,
    student_id: str | None,
) -> list[Any]:
    conditions: list[Any] = [DefenceAppointment.call_id == call_id]
    if states is not None:
        conditions.append(DefenceAppointment.state.in_(states))
    if slot_date is not None:
        conditions.append(DefenceSlot.slot_date == slot_date)
    if room_id is not None:
        conditions.append(DefenceAppointment.room_id == room_id)
    if teacher_id is not None:
        committee_exists = (
            select(CommitteeMember.id)
            .where(
                CommitteeMember.committee_id == DefenceAppointment.committee_id,
                CommitteeMember.teacher_id == teacher_id,
            )
            .exists()
        )
        supervisor_exists = (
            select(ThesisSupervisor.id)
            .join(ThesisAttempt, ThesisAttempt.thesis_id == ThesisSupervisor.thesis_id)
            .where(
                ThesisAttempt.id == DefenceAppointment.attempt_id,
                ThesisSupervisor.teacher_id == teacher_id,
            )
            .exists()
        )
        conditions.append(committee_exists | supervisor_exists)
    if student_id is not None:
        student_exists = (
            select(ThesisAttempt.id)
            .where(
                ThesisAttempt.id == DefenceAppointment.attempt_id,
                ThesisAttempt.student_id == student_id,
            )
            .exists()
        )
        conditions.append(student_exists)
    return conditions


def _appointment_query(
    *,
    call_id: str,
    states: tuple[str, ...] | None,
    slot_date: date | None,
    room_id: str | None,
    teacher_id: str | None,
    student_id: str | None,
) -> Select[tuple[DefenceAppointment]]:
    return (
        select(DefenceAppointment)
        .join(DefenceSlot, DefenceSlot.id == DefenceAppointment.slot_id)
        .join(Room, Room.id == DefenceAppointment.room_id)
        .where(
            *_appointment_conditions(
                call_id=call_id,
                states=states,
                slot_date=slot_date,
                room_id=room_id,
                teacher_id=teacher_id,
                student_id=student_id,
            )
        )
    )


def list_appointments(
    session: Session,
    *,
    call_id: str,
    states: tuple[str, ...] | None,
    slot_date: date | None,
    room_id: str | None,
    teacher_id: str | None,
    student_id: str | None,
    limit: int,
    offset: int,
) -> tuple[list[DefenceAppointment], int]:
    conditions = _appointment_conditions(
        call_id=call_id,
        states=states,
        slot_date=slot_date,
        room_id=room_id,
        teacher_id=teacher_id,
        student_id=student_id,
    )
    total = int(
        session.scalar(
            select(func.count(func.distinct(DefenceAppointment.id)))
            .select_from(DefenceAppointment)
            .join(DefenceSlot, DefenceSlot.id == DefenceAppointment.slot_id)
            .where(*conditions)
        )
        or 0
    )
    rows = list(
        session.scalars(
            _appointment_query(
                call_id=call_id,
                states=states,
                slot_date=slot_date,
                room_id=room_id,
                teacher_id=teacher_id,
                student_id=student_id,
            )
            .order_by(
                DefenceSlot.slot_date,
                DefenceSlot.start_time,
                Room.code,
                DefenceAppointment.id,
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def appointments_by_ids(
    session: Session,
    appointment_ids: list[str],
) -> list[DefenceAppointment]:
    if not appointment_ids:
        return []
    rows = list(
        session.scalars(
            select(DefenceAppointment)
            .where(DefenceAppointment.id.in_(appointment_ids))
            .order_by(DefenceAppointment.created_at, DefenceAppointment.id)
        ).all()
    )
    return rows


def list_runs_for_call(
    session: Session,
    *,
    call_id: str,
    status: str | None,
    limit: int,
    offset: int,
) -> tuple[list[SchedulingRun], int]:
    conditions = [SchedulingRun.call_id == call_id]
    if status is not None:
        conditions.append(SchedulingRun.status == status)
    query = select(SchedulingRun)
    count_query = select(func.count()).select_from(SchedulingRun)
    for condition in conditions:
        query = query.where(condition)
        count_query = count_query.where(condition)
    total = session.scalar(count_query) or 0
    items = list(
        session.scalars(
            query.order_by(SchedulingRun.created_at.desc(), SchedulingRun.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return items, total
