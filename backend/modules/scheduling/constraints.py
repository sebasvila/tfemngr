"""Shared appointment booking projections and constraint validation."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, time
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.committees import repository as committee_repository
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.people.models import Teacher
from backend.modules.reference.models import (
    DefenceCall,
    DefenceSlot,
    Room,
    RoomBlackout,
)
from backend.modules.scheduling import repository
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.scheduling.policy import (
    SCHEDULABLE_ATTEMPT_STATUSES,
    effective_consecutive_service_limit,
)
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.platform.problems import not_found as _not_found
from backend.shared.domain import RecordStatus


@dataclass(frozen=True)
class Booking:
    """A projected appointment used by constraint checks."""

    appointment_id: str
    attempt_id: str
    call_id: str
    slot_id: str
    slot_date: date
    start_time: time
    end_time: time
    room_id: str
    committee_id: str
    committee_member_ids: tuple[str, ...]
    supervisor_teacher_ids: tuple[str, ...]
    state: str


def overlaps(booking: Booking, slot: DefenceSlot) -> bool:
    return (
        booking.slot_date == slot.slot_date
        and booking.start_time < slot.end_time
        and slot.start_time < booking.end_time
    )


def booking_for(
    session: Session,
    appointment: DefenceAppointment,
    *,
    slot: DefenceSlot | None = None,
    room_id: str | None = None,
    state: str | None = None,
) -> Booking:
    current_slot = slot or session.get(DefenceSlot, appointment.slot_id)
    if current_slot is None:
        raise _not_found("The defence slot does not exist.")
    attempt = session.get(ThesisAttempt, appointment.attempt_id)
    if attempt is None:
        raise _not_found("The enrolment attempt does not exist.")
    members = committee_repository.list_members(session, appointment.committee_id)
    return Booking(
        appointment_id=appointment.id,
        attempt_id=appointment.attempt_id,
        call_id=appointment.call_id,
        slot_id=current_slot.id,
        slot_date=current_slot.slot_date,
        start_time=current_slot.start_time,
        end_time=current_slot.end_time,
        room_id=room_id or appointment.room_id,
        committee_id=appointment.committee_id,
        committee_member_ids=tuple(member.teacher_id for member in members),
        supervisor_teacher_ids=tuple(
            sorted(
                committee_repository.thesis_supervisor_teacher_ids(
                    session,
                    attempt.thesis_id,
                )
            )
        ),
        state=state or appointment.state,
    )


def load_bookings(
    session: Session,
    *,
    states: tuple[str, ...],
    exclude_ids: set[str] | None = None,
) -> list[Booking]:
    rows = session.scalars(
        select(DefenceAppointment).where(DefenceAppointment.state.in_(states))
    ).all()
    ignored = exclude_ids or set()
    return [
        booking_for(session, appointment) for appointment in rows if appointment.id not in ignored
    ]


def availability_factors(
    session: Session,
    *,
    teacher_ids: set[str],
    term_id: str,
    call_id: str,
) -> dict[str, Decimal]:
    factors = {teacher_id: Decimal("1") for teacher_id in teacher_ids}
    exclusions = committee_repository.list_active_exclusions(
        session,
        teacher_ids=teacher_ids,
        term_ids={term_id},
    )
    for exclusion in exclusions:
        if exclusion.defence_call_id not in (None, call_id):
            continue
        factors[exclusion.teacher_id] = min(
            factors[exclusion.teacher_id],
            exclusion.capacity_factor,
        )
    return factors


def appointment_rules_error(
    code: ErrorCode,
    rules: tuple[str, ...],
    detail: str,
) -> ProblemException:
    return ProblemException(
        status_code=409,
        code=code,
        detail=detail,
        errors=[ProblemFieldError(field="appointment", message=rule) for rule in rules],
    )


def _validate_booking_rules(
    session: Session,
    *,
    call: DefenceCall,
    candidate: Booking,
    all_bookings: list[Booking],
    slots_by_date: dict[date, list[DefenceSlot]],
    k_limit: int,
    candidate_ids: set[str],
    ignored_ids: set[str],
    verify_active_committee: bool,
) -> tuple[str, ...]:
    rules: set[str] = set()
    attempt = session.get(ThesisAttempt, candidate.attempt_id)
    if attempt is None or attempt.status not in SCHEDULABLE_ATTEMPT_STATUSES:
        rules.add("TARGET_NOT_SCHEDULABLE")
    else:
        active = repository.active_appointment_for_attempt(session, attempt.id)
        if active is not None and active.id not in candidate_ids and active.id not in ignored_ids:
            rules.add("ACTIVE_APPOINTMENT_CONFLICT")

    member_ids = candidate.committee_member_ids
    if verify_active_committee:
        committee = committee_repository.active_committee_for_attempt(
            session,
            candidate.attempt_id,
        )
        members = (
            committee_repository.list_members(session, committee.id)
            if committee is not None
            else []
        )
        member_ids = tuple(member.teacher_id for member in members)
        roles = {member.role for member in members}
        if (
            committee is None
            or committee.id != candidate.committee_id
            or len(members) != 3
            or len(set(member_ids)) != 3
            or roles != {"PRESIDENT", "FIRST_VOCAL", "SECOND_VOCAL"}
        ):
            rules.add("COMMITTEE_MISSING")
    elif len(member_ids) != 3 or len(set(member_ids)) != 3:
        rules.add("COMMITTEE_INVALID")

    supervisor_ids = set(candidate.supervisor_teacher_ids)
    if set(member_ids) & supervisor_ids:
        rules.add("COMMITTEE_INVALID")
    teachers = {
        teacher.id: teacher
        for teacher in session.scalars(select(Teacher).where(Teacher.id.in_(member_ids))).all()
    }
    if any(
        teacher_id not in teachers or teachers[teacher_id].status != RecordStatus.ACTIVE.value
        for teacher_id in member_ids
    ):
        rules.add("TEACHER_UNAVAILABLE")
    if attempt is not None and member_ids:
        factors = availability_factors(
            session,
            teacher_ids=set(member_ids),
            term_id=attempt.term_id,
            call_id=call.id,
        )
        if any(factor == 0 for factor in factors.values()):
            rules.add("TEACHER_UNAVAILABLE")

    slot = session.get(DefenceSlot, candidate.slot_id)
    if slot is None or slot.call_id != call.id:
        rules.add("SLOT_INVALID")
    room = session.get(Room, candidate.room_id)
    if room is None or room.status != RecordStatus.ACTIVE.value:
        rules.add("ROOM_INVALID")
    if slot is not None and session.scalar(
        select(RoomBlackout.id)
        .where(
            RoomBlackout.room_id == candidate.room_id,
            RoomBlackout.slot_id == slot.id,
        )
        .limit(1)
    ):
        rules.add("ROOM_BLACKOUT")

    if slot is not None and room is not None:
        room_count = sum(
            1
            for booking in all_bookings
            if booking.room_id == candidate.room_id and overlaps(booking, slot)
        )
        if room_count > room.concurrent_defences:
            rules.add("ROOM_CAPACITY")
        if call.max_simultaneous_defences is not None:
            call_count = sum(
                1
                for booking in all_bookings
                if booking.call_id == call.id and overlaps(booking, slot)
            )
            if call_count > call.max_simultaneous_defences:
                rules.add("CALL_CAPACITY")

        for teacher_id in member_ids:
            conflicts = sum(
                1
                for booking in all_bookings
                if teacher_id in booking.committee_member_ids and overlaps(booking, slot)
            )
            if conflicts > 1:
                rules.add("COMMITTEE_CONFLICT")
        for teacher_id in supervisor_ids:
            conflicts = sum(
                1
                for booking in all_bookings
                if teacher_id in (*booking.committee_member_ids, *booking.supervisor_teacher_ids)
                and overlaps(booking, slot)
            )
            if conflicts > 1:
                rules.add("SUPERVISOR_CONFLICT")

        for teacher_id in member_ids:
            for date_slots in slots_by_date.values():
                ordered = sorted(date_slots, key=lambda item: item.start_time)
                for index in range(0, max(0, len(ordered) - k_limit)):
                    window = ordered[index : index + k_limit + 1]
                    window_ids = {item.id for item in window}
                    count = sum(
                        1
                        for booking in all_bookings
                        if booking.call_id == call.id
                        and teacher_id in booking.committee_member_ids
                        and booking.slot_id in window_ids
                    )
                    if count > k_limit:
                        rules.add("CONSECUTIVE_LIMIT")

    return tuple(sorted(rules))


def _slots_by_date(session: Session, call: DefenceCall) -> dict[date, list[DefenceSlot]]:
    result: dict[date, list[DefenceSlot]] = {}
    for slot in repository.list_slots_for_call(session, call.id):
        result.setdefault(slot.slot_date, []).append(slot)
    return result


def validate_candidates(
    session: Session,
    *,
    call: DefenceCall,
    candidates: list[Booking],
    existing_bookings: list[Booking],
    ignored_ids: set[str],
) -> dict[str, tuple[str, ...]]:
    all_bookings = [*existing_bookings, *candidates]
    candidate_ids = {candidate.appointment_id for candidate in candidates}
    slots_by_date = _slots_by_date(session, call)
    k_limit = effective_consecutive_service_limit(call.consecutive_service_limit)
    return {
        candidate.appointment_id: _validate_booking_rules(
            session,
            call=call,
            candidate=candidate,
            all_bookings=all_bookings,
            slots_by_date=slots_by_date,
            k_limit=k_limit,
            candidate_ids=candidate_ids,
            ignored_ids=ignored_ids,
            verify_active_committee=True,
        )
        for candidate in candidates
    }


def validate_proposed_booking(
    session: Session,
    *,
    call: DefenceCall,
    candidate: Booking,
    existing_bookings: list[Booking],
    ignored_ids: set[str],
) -> tuple[str, ...]:
    """Validate a proposed committee and slot without an active committee row."""

    return _validate_booking_rules(
        session,
        call=call,
        candidate=candidate,
        all_bookings=[*existing_bookings, candidate],
        slots_by_date=_slots_by_date(session, call),
        k_limit=effective_consecutive_service_limit(call.consecutive_service_limit),
        candidate_ids={candidate.appointment_id},
        ignored_ids=ignored_ids,
        verify_active_committee=False,
    )


def room_candidates(
    session: Session,
    *,
    call: DefenceCall,
    old: Booking,
    target_slot: DefenceSlot,
    existing_bookings: list[Booking],
    target_state: str,
) -> tuple[Room, Booking]:
    rooms = list(
        session.scalars(
            select(Room)
            .where(Room.status == RecordStatus.ACTIVE.value)
            .order_by(Room.code, Room.id)
        ).all()
    )
    ordered = sorted(
        rooms,
        key=lambda room: (
            0 if room.id == old.room_id else 1,
            sum(
                1
                for booking in existing_bookings
                if booking.room_id == room.id and overlaps(booking, target_slot)
            ),
            room.code,
            room.id,
        ),
    )
    last_rules: tuple[str, ...] = ("NO_ROOM_SLOT",)
    for room in ordered:
        candidate = replace(
            old,
            appointment_id="",
            slot_id=target_slot.id,
            slot_date=target_slot.slot_date,
            start_time=target_slot.start_time,
            end_time=target_slot.end_time,
            room_id=room.id,
            state=target_state,
        )
        rules = validate_candidates(
            session,
            call=call,
            candidates=[candidate],
            existing_bookings=existing_bookings,
            ignored_ids={old.appointment_id},
        ).get("", ())
        if not rules:
            return room, candidate
        last_rules = rules or last_rules
    raise appointment_rules_error(
        ErrorCode.APPOINTMENT_CONSTRAINT_VIOLATED,
        last_rules,
        "No room can host the appointment in the selected slot.",
    )
