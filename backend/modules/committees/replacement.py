"""Post-scheduling committee replacement selection and revalidation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.committees.models import CommitteeMember
from backend.modules.committees.planner import (
    CandidateTriple,
    CommitteePlanDiagnostic,
    CommitteeTarget,
    PlannedMember,
    PlannerTeacher,
    generate_candidates,
    member_rule_violations,
    plan_member,
)
from backend.modules.committees.policy import COMMITTEE_ROLES
from backend.modules.reference.models import DefenceCall, DefenceSlot, Room
from backend.modules.scheduling import repository as scheduling_repository
from backend.modules.scheduling.constraints import (
    Booking,
    load_bookings,
    validate_proposed_booking,
)
from backend.modules.scheduling.models import DefenceAppointment
from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeReplacementScope,
    DefenceAppointmentState,
    RecordStatus,
)


@dataclass(frozen=True)
class ReplacementSelection:
    """A feasible committee and appointment placement."""

    members: tuple[PlannedMember, ...]
    slot_id: str
    room_id: str


def _teacher_load(teacher: PlannerTeacher) -> Decimal:
    return Decimal(teacher.service_count + 1) / teacher.capacity_units


def _member_order(members: tuple[PlannedMember, ...]) -> tuple[PlannedMember, ...]:
    return tuple(sorted(members, key=lambda member: COMMITTEE_ROLES.index(member.role)))


def _main_area_covered(
    target: CommitteeTarget,
    members: tuple[PlannedMember, ...],
) -> bool:
    return any(
        member.role
        in {
            CommitteeMemberRole.PRESIDENT,
            CommitteeMemberRole.FIRST_VOCAL,
        }
        and target.main_area_id in member.area_ids
        for member in members
    )


def _diagnostic(
    target: CommitteeTarget,
    message: str,
    blocking_rules: tuple[str, ...],
) -> CommitteePlanDiagnostic:
    return CommitteePlanDiagnostic(
        code="COMMITTEE_REPLACEMENT_INFEASIBLE",
        attempt_id=target.attempt_id,
        thesis_id=target.thesis_id,
        message=message,
        blocking_rules=blocking_rules,
    )


def _single_member_sets(
    target: CommitteeTarget,
    old_members: list[CommitteeMember],
    teachers: tuple[PlannerTeacher, ...],
    replaced_member_id: str,
    requested_teacher_id: str | None,
    discarded_teacher_ids: set[str],
) -> tuple[list[tuple[PlannedMember, ...]], tuple[str, ...]]:
    old_roles = {CommitteeMemberRole(member.role): member for member in old_members}
    if len(old_roles) != len(COMMITTEE_ROLES):
        return [], ("INCOMPLETE_COMMITTEE",)
    replaced = next(
        (member for member in old_members if member.id == replaced_member_id),
        None,
    )
    if replaced is None:
        return [], ("REPLACED_MEMBER_NOT_FOUND",)
    replaced_role = CommitteeMemberRole(replaced.role)
    old_teacher_ids = {member.teacher_id for member in old_members}
    excluded_teacher_ids = old_teacher_ids | discarded_teacher_ids
    planned_fixed: list[PlannedMember] = []
    fixed_violations: set[str] = set()
    for role, member in old_roles.items():
        if member.id == replaced_member_id:
            continue
        teacher = next(
            (item for item in teachers if item.teacher_id == member.teacher_id),
            None,
        )
        if teacher is None:
            fixed_violations.add("INACTIVE_MEMBER")
            continue
        violations = member_rule_violations(target, teacher, role)
        if violations:
            fixed_violations.update(violations)
            continue
        planned_fixed.append(plan_member(target, teacher, role))
    if fixed_violations:
        return [], tuple(sorted(fixed_violations))

    candidates: list[tuple[tuple[Decimal, datetime, str], PlannedMember]] = []
    blocking: set[str] = set()
    for teacher in teachers:
        if teacher.teacher_id in excluded_teacher_ids:
            if teacher.teacher_id in discarded_teacher_ids and not member_rule_violations(
                target, teacher, replaced_role
            ):
                blocking.add("PREVIOUS_MEMBER_EXCLUDED")
            continue
        if requested_teacher_id is not None and teacher.teacher_id != requested_teacher_id:
            continue
        violations = member_rule_violations(target, teacher, replaced_role)
        if violations:
            blocking.update(violations)
            continue
        planned = plan_member(target, teacher, replaced_role)
        members = _member_order(tuple(planned_fixed + [planned]))
        if not _main_area_covered(target, members):
            blocking.add("MAIN_AREA_COVERAGE")
            continue
        candidates.append(
            (
                (
                    _teacher_load(teacher),
                    teacher.last_served_at or datetime.min.replace(tzinfo=UTC),
                    teacher.teacher_id,
                ),
                planned,
            )
        )
    if not candidates:
        if requested_teacher_id is not None:
            blocking.add("REQUESTED_TEACHER_INELIGIBLE")
        if not blocking:
            blocking.add("NO_ELIGIBLE_REPLACEMENT")
        return [], tuple(sorted(blocking))
    candidates.sort(key=lambda item: item[0])
    return [_member_order(tuple(planned_fixed + [planned])) for _, planned in candidates], tuple(
        sorted(blocking)
    )


def _full_member_sets(
    target: CommitteeTarget,
    old_members: list[CommitteeMember],
    teachers: tuple[PlannerTeacher, ...],
    discarded_teacher_ids: set[str],
) -> tuple[list[tuple[PlannedMember, ...]], tuple[str, ...]]:
    excluded_teacher_ids = {member.teacher_id for member in old_members} | discarded_teacher_ids
    pool = tuple(teacher for teacher in teachers if teacher.teacher_id not in excluded_teacher_ids)
    candidates = generate_candidates(target, pool)
    if not candidates.triples:
        return [], candidates.blocking_rules or ("NO_ELIGIBLE_REPLACEMENT",)

    def key(triple: CandidateTriple) -> tuple[Any, ...]:
        loads = tuple(_teacher_load(member) for member in triple.members)
        return (
            max(loads),
            sum((load * load for load in loads), Decimal("0")),
            tuple(
                (
                    member.last_served_at or datetime.min.replace(tzinfo=UTC),
                    member.teacher_id,
                )
                for member in triple.members
            ),
            tuple(member.teacher_id for member in triple.members),
        )

    ordered = sorted(candidates.triples, key=key)
    return [
        _member_order(
            (
                plan_member(target, triple.president, CommitteeMemberRole.PRESIDENT),
                plan_member(
                    target,
                    triple.first_vocal,
                    CommitteeMemberRole.FIRST_VOCAL,
                ),
                plan_member(
                    target,
                    triple.second_vocal,
                    CommitteeMemberRole.SECOND_VOCAL,
                ),
            )
        )
        for triple in ordered
    ], ()


def _member_sets(
    target: CommitteeTarget,
    old_members: list[CommitteeMember],
    teachers: tuple[PlannerTeacher, ...],
    *,
    replaced_member_id: str | None,
    requested_teacher_id: str | None,
    scope: CommitteeReplacementScope,
    discarded_teacher_ids: set[str],
) -> tuple[list[tuple[PlannedMember, ...]], tuple[str, ...]]:
    if scope is CommitteeReplacementScope.SINGLE_MEMBER:
        if replaced_member_id is None:
            return [], ("REPLACED_MEMBER_NOT_FOUND",)
        return _single_member_sets(
            target,
            old_members,
            teachers,
            replaced_member_id,
            requested_teacher_id,
            discarded_teacher_ids,
        )
    return _full_member_sets(
        target,
        old_members,
        teachers,
        discarded_teacher_ids,
    )


def single_member_candidates(
    target: CommitteeTarget,
    old_members: list[CommitteeMember],
    teachers: tuple[PlannerTeacher, ...],
    replaced_member_id: str,
    discarded_teacher_ids: set[str],
) -> tuple[list[tuple[PlannedMember, ...]], tuple[str, ...]]:
    """Return every hard-rule-valid single-member replacement set."""

    return _single_member_sets(
        target,
        old_members,
        teachers,
        replaced_member_id,
        None,
        discarded_teacher_ids,
    )


def fixed_replacement_candidates(
    session: Session,
    *,
    call: DefenceCall,
    target: CommitteeTarget,
    appointment: DefenceAppointment,
    member_sets: list[tuple[PlannedMember, ...]],
) -> list[tuple[PlannedMember, ...]]:
    """Keep candidate committees that remain feasible at the fixed slot and room."""

    slot = session.get(DefenceSlot, appointment.slot_id)
    room = session.get(Room, appointment.room_id)
    if slot is None or room is None:
        return []
    existing = load_bookings(
        session,
        states=(
            DefenceAppointmentState.PROVISIONAL.value,
            DefenceAppointmentState.CONFIRMED.value,
        ),
        exclude_ids={appointment.id},
    )
    feasible: list[tuple[PlannedMember, ...]] = []
    for members in member_sets:
        candidate = Booking(
            appointment_id=appointment.id,
            attempt_id=appointment.attempt_id,
            call_id=appointment.call_id,
            slot_id=slot.id,
            slot_date=slot.slot_date,
            start_time=slot.start_time,
            end_time=slot.end_time,
            room_id=room.id,
            committee_id=appointment.committee_id,
            committee_member_ids=tuple(member.teacher_id for member in members),
            supervisor_teacher_ids=tuple(sorted(target.supervisor_teacher_ids)),
            state=appointment.state,
        )
        rules = validate_proposed_booking(
            session,
            call=call,
            candidate=candidate,
            existing_bookings=existing,
            ignored_ids={appointment.id},
        )
        if not rules:
            feasible.append(members)
    return feasible


def select_fixed_replacement(
    session: Session,
    *,
    call: DefenceCall,
    target: CommitteeTarget,
    old_members: list[CommitteeMember],
    teachers: tuple[PlannerTeacher, ...],
    replaced_member_id: str | None,
    requested_teacher_id: str | None,
    scope: CommitteeReplacementScope,
    appointment: DefenceAppointment,
    discarded_teacher_ids: set[str],
) -> ReplacementSelection | CommitteePlanDiagnostic:
    """Choose the best committee that keeps the appointment slot and room."""

    member_sets, blocking = _member_sets(
        target,
        old_members,
        teachers,
        replaced_member_id=replaced_member_id,
        requested_teacher_id=requested_teacher_id,
        scope=scope,
        discarded_teacher_ids=discarded_teacher_ids,
    )
    if not member_sets:
        return _diagnostic(
            target,
            "No eligible replacement committee exists.",
            blocking or ("NO_ELIGIBLE_REPLACEMENT",),
        )

    slot = session.get(DefenceSlot, appointment.slot_id)
    room = session.get(Room, appointment.room_id)
    if slot is None or room is None:
        return _diagnostic(
            target,
            "The appointment slot or room no longer exists.",
            tuple(
                rule
                for rule, missing in (
                    ("SLOT_INVALID", slot is None),
                    ("ROOM_INVALID", room is None),
                )
                if missing
            ),
        )

    existing = load_bookings(
        session,
        states=(
            DefenceAppointmentState.PROVISIONAL.value,
            DefenceAppointmentState.CONFIRMED.value,
        ),
        exclude_ids={appointment.id},
    )
    observed: set[str] = set(blocking)
    for members in member_sets:
        candidate = Booking(
            appointment_id=appointment.id,
            attempt_id=appointment.attempt_id,
            call_id=appointment.call_id,
            slot_id=slot.id,
            slot_date=slot.slot_date,
            start_time=slot.start_time,
            end_time=slot.end_time,
            room_id=room.id,
            committee_id=appointment.committee_id,
            committee_member_ids=tuple(member.teacher_id for member in members),
            supervisor_teacher_ids=tuple(sorted(target.supervisor_teacher_ids)),
            state=appointment.state,
        )
        rules = validate_proposed_booking(
            session,
            call=call,
            candidate=candidate,
            existing_bookings=existing,
            ignored_ids={appointment.id},
        )
        if not rules:
            return ReplacementSelection(
                members=members,
                slot_id=slot.id,
                room_id=room.id,
            )
        observed.update(rules)

    return _diagnostic(
        target,
        "No eligible committee can keep the appointment slot and room.",
        tuple(sorted(observed or {"NO_ELIGIBLE_REPLACEMENT"})),
    )


def select_movable_replacement(
    session: Session,
    *,
    call: DefenceCall,
    target: CommitteeTarget,
    old_members: list[CommitteeMember],
    teachers: tuple[PlannerTeacher, ...],
    replaced_member_id: str | None,
    requested_teacher_id: str | None,
    scope: CommitteeReplacementScope,
    appointment: DefenceAppointment,
    discarded_teacher_ids: set[str],
) -> ReplacementSelection | CommitteePlanDiagnostic:
    """Choose the best committee and the nearest valid slot and room."""

    member_sets, blocking = _member_sets(
        target,
        old_members,
        teachers,
        replaced_member_id=replaced_member_id,
        requested_teacher_id=requested_teacher_id,
        scope=scope,
        discarded_teacher_ids=discarded_teacher_ids,
    )
    if not member_sets:
        return _diagnostic(
            target,
            "No eligible replacement committee exists.",
            blocking or ("NO_ELIGIBLE_REPLACEMENT",),
        )

    slots = sorted(
        scheduling_repository.list_slots_for_call(session, call.id),
        key=lambda slot: (
            slot.id != appointment.slot_id,
            slot.slot_date,
            slot.start_time,
            slot.id,
        ),
    )
    if not slots:
        return _diagnostic(
            target,
            "The defence call has no slot for a replacement.",
            ("SLOT_INVALID",),
        )
    rooms = sorted(
        session.scalars(
            select(Room)
            .where(Room.status == RecordStatus.ACTIVE.value)
            .order_by(Room.code, Room.id)
        ).all(),
        key=lambda room: (room.id != appointment.room_id, room.code, room.id),
    )
    if not rooms:
        return _diagnostic(
            target,
            "The defence call has no active room for a replacement.",
            ("ROOM_INVALID",),
        )

    existing = load_bookings(
        session,
        states=(
            DefenceAppointmentState.PROVISIONAL.value,
            DefenceAppointmentState.CONFIRMED.value,
        ),
        exclude_ids={appointment.id},
    )
    observed: set[str] = set(blocking)
    slot_wide = {
        "COMMITTEE_CONFLICT",
        "SUPERVISOR_CONFLICT",
        "CONSECUTIVE_LIMIT",
        "CALL_CAPACITY",
        "TEACHER_UNAVAILABLE",
        "SLOT_INVALID",
    }
    for members in member_sets:
        for slot in slots:
            for room in rooms:
                candidate = Booking(
                    appointment_id=appointment.id,
                    attempt_id=appointment.attempt_id,
                    call_id=appointment.call_id,
                    slot_id=slot.id,
                    slot_date=slot.slot_date,
                    start_time=slot.start_time,
                    end_time=slot.end_time,
                    room_id=room.id,
                    committee_id=appointment.committee_id,
                    committee_member_ids=tuple(member.teacher_id for member in members),
                    supervisor_teacher_ids=tuple(sorted(target.supervisor_teacher_ids)),
                    state=appointment.state,
                )
                rules = validate_proposed_booking(
                    session,
                    call=call,
                    candidate=candidate,
                    existing_bookings=existing,
                    ignored_ids={appointment.id},
                )
                if not rules:
                    return ReplacementSelection(
                        members=members,
                        slot_id=slot.id,
                        room_id=room.id,
                    )
                observed.update(rules)
                if {
                    "TARGET_NOT_SCHEDULABLE",
                    "ACTIVE_APPOINTMENT_CONFLICT",
                    "COMMITTEE_INVALID",
                } & set(rules):
                    return _diagnostic(
                        target,
                        "The replacement cannot be placed for this target.",
                        tuple(sorted(observed)),
                    )
                if slot_wide & set(rules):
                    break

    return _diagnostic(
        target,
        "No eligible committee can be placed in a valid slot and room.",
        tuple(sorted(observed or {"NO_ELIGIBLE_REPLACEMENT"})),
    )
