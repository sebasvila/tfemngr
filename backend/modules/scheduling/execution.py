"""Frozen scheduling snapshots, CP-SAT execution, and atomic plan persistence."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.committees import repository as committee_repository
from backend.modules.committees.models import Committee, CommitteeMember
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.people.models import Teacher, TeacherAvailabilityExclusion
from backend.modules.reference.models import (
    DefenceCall,
    DefenceSlot,
    DefenceSlotPattern,
)
from backend.modules.registrar.models import RegistrarTask
from backend.modules.registrar.service import create_task_item_in_transaction
from backend.modules.scheduling import repository
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.scheduling.planner import (
    CpSatSchedulingPlanner,
    SchedulingPlanAssignment,
    SchedulingPlanDiagnostic,
    SchedulingPlanFixedAppointment,
    SchedulingPlanner,
    SchedulingPlannerError,
    SchedulingPlanParameters,
    SchedulingPlanRequest,
    SchedulingPlanResult,
    SchedulingPlanRoom,
    SchedulingPlanSlot,
    SchedulingPlanTarget,
)
from backend.modules.scheduling.policy import (
    SCHEDULABLE_ATTEMPT_STATUSES,
    SCHEDULING_POLICY_VERSION,
    SCHEDULING_RELATIVE_GAP_LIMIT,
    SCHEDULING_SOLVER_SEED,
    SCHEDULING_SOLVER_WORKERS,
    effective_consecutive_service_limit,
    effective_solver_time_limit,
)
from backend.platform.db import Database
from backend.shared.domain import (
    CommitteeStatus,
    DefenceAppointmentState,
    RecordStatus,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    SchedulingRunStatus,
    SchedulingSolverStatus,
)
from backend.shared.time import utc_now

_ACTIVE_APPOINTMENT_STATES = (
    DefenceAppointmentState.PROVISIONAL.value,
    DefenceAppointmentState.CONFIRMED.value,
)


class StaleSnapshotError(RuntimeError):
    """The current rows no longer match the frozen planning inputs."""


class LeaseLostError(RuntimeError):
    """The worker no longer owns the run lease."""


@dataclass(frozen=True)
class SnapshotTarget:
    attempt_id: str
    thesis_id: str
    student_id: str
    committee_id: str
    committee_version: int
    committee_member_ids: tuple[str, ...]
    committee_roles: tuple[tuple[str, str], ...]
    supervisor_teacher_ids: tuple[str, ...]
    attempt_version: int
    attempt_status: str
    availability_factor: Decimal
    existing_appointment_id: str | None
    existing_appointment_version: int | None
    existing_slot_id: str | None
    existing_room_id: str | None


@dataclass(frozen=True)
class SnapshotFixedAppointment:
    appointment_id: str
    attempt_id: str
    slot_id: str | None
    slot_date: date
    start_time: time
    end_time: time
    room_id: str
    committee_member_ids: tuple[str, ...]
    supervisor_teacher_ids: tuple[str, ...]
    same_call: bool
    state: str
    version: int


@dataclass(frozen=True)
class SchedulingSnapshot:
    run_id: str
    call_id: str
    term_id: str
    snapshot_at: datetime
    timezone: str
    call_version: int
    call_status: str
    pattern_id: str
    pattern_version: int
    parameters: SchedulingPlanParameters
    targets: tuple[SnapshotTarget, ...]
    slots: tuple[SchedulingPlanSlot, ...]
    rooms: tuple[SchedulingPlanRoom, ...]
    teacher_statuses: tuple[tuple[str, str], ...]
    blackouts: frozenset[tuple[str, str]]
    fixed_appointments: tuple[SnapshotFixedAppointment, ...]
    availability_snapshot: tuple[dict[str, Any], ...]
    diagnostics: tuple[SchedulingPlanDiagnostic, ...]
    fingerprint: str

    def planner_targets(self) -> tuple[SchedulingPlanTarget, ...]:
        return tuple(
            SchedulingPlanTarget(
                attempt_id=target.attempt_id,
                thesis_id=target.thesis_id,
                committee_id=target.committee_id,
                committee_member_ids=target.committee_member_ids,
                supervisor_teacher_ids=target.supervisor_teacher_ids,
                existing_appointment_id=target.existing_appointment_id,
                existing_slot_id=target.existing_slot_id,
                existing_room_id=target.existing_room_id,
            )
            for target in self.targets
        )

    def planner_fixed(self) -> tuple[SchedulingPlanFixedAppointment, ...]:
        return tuple(
            SchedulingPlanFixedAppointment(
                appointment_id=fixed.appointment_id,
                attempt_id=fixed.attempt_id,
                slot_id=fixed.slot_id,
                slot_date=fixed.slot_date,
                start_time=fixed.start_time,
                end_time=fixed.end_time,
                room_id=fixed.room_id,
                committee_member_ids=fixed.committee_member_ids,
                supervisor_teacher_ids=fixed.supervisor_teacher_ids,
                same_call=fixed.same_call,
            )
            for fixed in self.fixed_appointments
        )

    def planner_request(self) -> SchedulingPlanRequest:
        return SchedulingPlanRequest(
            parameters=self.parameters,
            targets=self.planner_targets(),
            slots=self.slots,
            rooms=self.rooms,
            blackouts=self.blackouts,
            fixed_appointments=self.planner_fixed(),
        )

    def slot_snapshot_json(self) -> str:
        return _json(
            {
                "pattern_id": self.pattern_id,
                "pattern_version": self.pattern_version,
                "slots": [
                    {
                        "id": slot.id,
                        "slot_date": slot.slot_date.isoformat(),
                        "start_time": slot.start_time.isoformat(),
                        "end_time": slot.end_time.isoformat(),
                        "ordinal": slot.ordinal,
                    }
                    for slot in self.slots
                ],
            }
        )

    def room_snapshot_json(self) -> str:
        return _json(
            [
                {
                    "id": room.id,
                    "code": room.code,
                    "capacity": room.capacity,
                    "ordinal": room.ordinal,
                    "version": room.version,
                    "status": room.status,
                }
                for room in self.rooms
            ]
        )

    def blackout_snapshot_json(self) -> str:
        return _json(
            [
                {"room_id": room_id, "slot_id": slot_id}
                for room_id, slot_id in sorted(self.blackouts)
            ]
        )

    def availability_snapshot_json(self) -> str:
        return _json(list(self.availability_snapshot))

    def fixed_appointments_snapshot_json(self) -> str:
        return _json(
            [
                {
                    "appointment_id": fixed.appointment_id,
                    "attempt_id": fixed.attempt_id,
                    "slot_id": fixed.slot_id,
                    "slot_date": fixed.slot_date.isoformat(),
                    "start_time": fixed.start_time.isoformat(),
                    "end_time": fixed.end_time.isoformat(),
                    "room_id": fixed.room_id,
                    "committee_member_ids": list(fixed.committee_member_ids),
                    "supervisor_teacher_ids": list(fixed.supervisor_teacher_ids),
                    "same_call": fixed.same_call,
                    "state": fixed.state,
                    "version": fixed.version,
                }
                for fixed in self.fixed_appointments
            ]
        )

    @property
    def target_count(self) -> int:
        return len(self.targets)

    @property
    def has_diagnostics(self) -> bool:
        return bool(self.diagnostics)


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _fingerprint_payload(snapshot: SchedulingSnapshot) -> dict[str, Any]:
    return {
        "run_id": snapshot.run_id,
        "call_id": snapshot.call_id,
        "term_id": snapshot.term_id,
        "call_version": snapshot.call_version,
        "call_status": snapshot.call_status,
        "pattern_id": snapshot.pattern_id,
        "pattern_version": snapshot.pattern_version,
        "parameters": asdict(snapshot.parameters),
        "targets": [
            {
                "attempt_id": target.attempt_id,
                "thesis_id": target.thesis_id,
                "student_id": target.student_id,
                "committee_id": target.committee_id,
                "committee_version": target.committee_version,
                "committee_member_ids": list(target.committee_member_ids),
                "committee_roles": [list(item) for item in target.committee_roles],
                "supervisor_teacher_ids": list(target.supervisor_teacher_ids),
                "attempt_version": target.attempt_version,
                "attempt_status": target.attempt_status,
                "availability_factor": target.availability_factor,
                "existing_appointment_id": target.existing_appointment_id,
                "existing_appointment_version": target.existing_appointment_version,
                "existing_slot_id": target.existing_slot_id,
                "existing_room_id": target.existing_room_id,
            }
            for target in snapshot.targets
        ],
        "slots": [
            {
                "id": slot.id,
                "slot_date": slot.slot_date.isoformat(),
                "start_time": slot.start_time.isoformat(),
                "end_time": slot.end_time.isoformat(),
                "ordinal": slot.ordinal,
            }
            for slot in snapshot.slots
        ],
        "rooms": [
            {
                "id": room.id,
                "code": room.code,
                "capacity": room.capacity,
                "ordinal": room.ordinal,
                "version": room.version,
                "status": room.status,
            }
            for room in snapshot.rooms
        ],
        "teacher_statuses": [list(item) for item in snapshot.teacher_statuses],
        "blackouts": sorted([list(pair) for pair in snapshot.blackouts]),
        "fixed_appointments": [
            {
                "appointment_id": fixed.appointment_id,
                "attempt_id": fixed.attempt_id,
                "slot_id": fixed.slot_id,
                "slot_date": fixed.slot_date.isoformat(),
                "start_time": fixed.start_time.isoformat(),
                "end_time": fixed.end_time.isoformat(),
                "room_id": fixed.room_id,
                "committee_member_ids": list(fixed.committee_member_ids),
                "supervisor_teacher_ids": list(fixed.supervisor_teacher_ids),
                "same_call": fixed.same_call,
                "state": fixed.state,
                "version": fixed.version,
            }
            for fixed in snapshot.fixed_appointments
        ],
        "availability": list(snapshot.availability_snapshot),
    }


def _fingerprint(snapshot: SchedulingSnapshot) -> str:
    return hashlib.sha256(_json(_fingerprint_payload(snapshot)).encode("utf-8")).hexdigest()


def _diagnostic(
    code: str,
    *,
    target: SnapshotTarget | None = None,
    attempt_id: str | None = None,
    thesis_id: str | None = None,
    message: str,
    blocking_rules: tuple[str, ...],
) -> SchedulingPlanDiagnostic:
    return SchedulingPlanDiagnostic(
        code=code,
        attempt_id=target.attempt_id if target is not None else attempt_id,
        thesis_id=target.thesis_id if target is not None else thesis_id,
        message=message,
        blocking_rules=blocking_rules,
    )


def _factor_for_teacher(
    exclusions: list[TeacherAvailabilityExclusion],
    *,
    teacher_id: str,
    call_id: str,
) -> Decimal:
    factor = Decimal("1")
    for exclusion in exclusions:
        if exclusion.teacher_id != teacher_id:
            continue
        if exclusion.defence_call_id in (None, call_id):
            factor = min(factor, exclusion.capacity_factor)
    return factor


def _active_committee(
    session: Session,
    attempt_id: str,
) -> Committee | None:
    return session.scalar(
        select(Committee).where(
            Committee.attempt_id == attempt_id,
            Committee.status == CommitteeStatus.ACTIVE.value,
        )
    )


def _members_for_committee(
    session: Session,
    committee_id: str,
) -> list[CommitteeMember]:
    return list(
        session.scalars(
            select(CommitteeMember)
            .where(
                CommitteeMember.committee_id == committee_id,
            )
            .order_by(CommitteeMember.role, CommitteeMember.teacher_id)
        ).all()
    )


def _overlaps_slot(
    slot: SchedulingPlanSlot,
    *,
    slot_date: date,
    start_time: time,
    end_time: time,
) -> bool:
    return slot.slot_date == slot_date and slot.start_time < end_time and start_time < slot.end_time


def _load_snapshot(
    session: Session,
    run: SchedulingRun,
    *,
    now: datetime | None = None,
    timezone: str = "Europe/Andorra",
) -> SchedulingSnapshot:
    call = session.get(DefenceCall, run.call_id)
    if call is None:
        raise SchedulingPlannerError("MODEL_INVALID", "The defence call does not exist.")
    pattern = session.scalar(
        select(DefenceSlotPattern).where(DefenceSlotPattern.call_id == call.id)
    )
    tz = ZoneInfo(timezone)
    current = (now or utc_now()).astimezone(tz)
    slots_raw = [
        slot
        for slot in repository.list_slots_for_call(session, call.id)
        if datetime.combine(slot.slot_date, slot.start_time, tzinfo=tz) > current
    ]
    rooms_raw = repository.list_active_rooms(session)
    slots = tuple(
        SchedulingPlanSlot(
            id=slot.id,
            slot_date=slot.slot_date,
            start_time=slot.start_time,
            end_time=slot.end_time,
            ordinal=index,
        )
        for index, slot in enumerate(slots_raw)
    )
    rooms = tuple(
        SchedulingPlanRoom(
            id=room.id,
            code=room.code,
            capacity=room.concurrent_defences,
            ordinal=index,
            version=room.version,
            status=room.status,
        )
        for index, room in enumerate(rooms_raw)
    )
    blackouts = frozenset(
        (row.room_id, row.slot_id) for row in repository.list_blackouts_for_call(session, call.id)
    )
    parameters = _parameters(run)
    targets_raw = _load_targets(session, run)
    diagnostics: list[SchedulingPlanDiagnostic] = []
    targets: list[SnapshotTarget] = []
    target_existing_ids: set[str] = set()
    teacher_statuses: dict[str, str] = {}

    for target in targets_raw:
        attempt = session.get(ThesisAttempt, target["attempt_id"])
        if attempt is None:
            diagnostics.append(
                _diagnostic(
                    "TARGET_NOT_SCHEDULABLE",
                    attempt_id=target["attempt_id"],
                    thesis_id=target["thesis_id"],
                    message="The enrolment attempt no longer exists.",
                    blocking_rules=("TARGET_NOT_SCHEDULABLE",),
                )
            )
            continue
        if attempt.call_id != call.id:
            diagnostics.append(
                _diagnostic(
                    "TARGET_NOT_SCHEDULABLE",
                    attempt_id=attempt.id,
                    thesis_id=attempt.thesis_id,
                    message="The enrolment attempt no longer belongs to this call.",
                    blocking_rules=("TARGET_NOT_SCHEDULABLE",),
                )
            )
            continue
        if attempt.status not in SCHEDULABLE_ATTEMPT_STATUSES:
            diagnostics.append(
                _diagnostic(
                    "ATTEMPT_NOT_SCHEDULABLE",
                    attempt_id=attempt.id,
                    thesis_id=attempt.thesis_id,
                    message="The enrolment attempt is no longer schedulable.",
                    blocking_rules=("ATTEMPT_NOT_SCHEDULABLE",),
                )
            )
            continue
        committee = _active_committee(session, attempt.id)
        if committee is None:
            diagnostics.append(
                _diagnostic(
                    "COMMITTEE_MISSING",
                    attempt_id=attempt.id,
                    thesis_id=attempt.thesis_id,
                    message="The enrolment attempt has no active committee.",
                    blocking_rules=("COMMITTEE_MISSING",),
                )
            )
            continue
        members = _members_for_committee(session, committee.id)
        member_ids = tuple(member.teacher_id for member in members)
        roles = {member.role for member in members}
        if (
            len(members) != 3
            or len(set(member_ids)) != 3
            or roles != {"PRESIDENT", "FIRST_VOCAL", "SECOND_VOCAL"}
        ):
            diagnostics.append(
                _diagnostic(
                    "COMMITTEE_INVALID",
                    attempt_id=attempt.id,
                    thesis_id=attempt.thesis_id,
                    message="The active committee is incomplete or invalid.",
                    blocking_rules=("COMMITTEE_INVALID",),
                )
            )
            continue
        supervisor_ids = committee_repository.thesis_supervisor_teacher_ids(
            session,
            attempt.thesis_id,
        )
        if set(member_ids) & supervisor_ids:
            diagnostics.append(
                _diagnostic(
                    "COMMITTEE_INVALID",
                    attempt_id=attempt.id,
                    thesis_id=attempt.thesis_id,
                    message="A committee member also supervises the thesis.",
                    blocking_rules=("COMMITTEE_INVALID", "SUPERVISOR_CONFLICT"),
                )
            )
            continue
        teachers = {
            teacher.id: teacher
            for teacher in session.scalars(select(Teacher).where(Teacher.id.in_(member_ids))).all()
        }
        for teacher_id, teacher in teachers.items():
            teacher_statuses[teacher_id] = teacher.status
        if any(
            teacher_id not in teachers or teachers[teacher_id].status != RecordStatus.ACTIVE.value
            for teacher_id in member_ids
        ):
            diagnostics.append(
                _diagnostic(
                    "TEACHER_UNAVAILABLE",
                    attempt_id=attempt.id,
                    thesis_id=attempt.thesis_id,
                    message="A committee member is not an active teacher.",
                    blocking_rules=("TEACHER_UNAVAILABLE",),
                )
            )
            continue
        exclusions = committee_repository.list_active_exclusions(
            session,
            teacher_ids=set(member_ids),
            term_ids={attempt.term_id},
        )
        factors = [
            _factor_for_teacher(exclusions, teacher_id=teacher_id, call_id=call.id)
            for teacher_id in member_ids
        ]
        if any(factor == 0 for factor in factors):
            diagnostics.append(
                _diagnostic(
                    "TEACHER_UNAVAILABLE",
                    attempt_id=attempt.id,
                    thesis_id=attempt.thesis_id,
                    message="A committee member is set aside for this call.",
                    blocking_rules=("TEACHER_UNAVAILABLE",),
                )
            )
            continue
        existing = repository.active_appointment_for_attempt(session, attempt.id)
        if existing is not None and existing.state == DefenceAppointmentState.CONFIRMED.value:
            diagnostics.append(
                _diagnostic(
                    "TARGET_NOT_SCHEDULABLE",
                    attempt_id=attempt.id,
                    thesis_id=attempt.thesis_id,
                    message="The attempt already has a confirmed appointment.",
                    blocking_rules=("TARGET_ALREADY_CONFIRMED",),
                )
            )
            continue
        if existing is not None:
            target_existing_ids.add(existing.id)
        targets.append(
            SnapshotTarget(
                attempt_id=attempt.id,
                thesis_id=attempt.thesis_id,
                student_id=attempt.student_id,
                committee_id=committee.id,
                committee_version=committee.version,
                committee_member_ids=member_ids,
                committee_roles=tuple(
                    sorted((member.teacher_id, member.role) for member in members)
                ),
                supervisor_teacher_ids=tuple(sorted(supervisor_ids)),
                attempt_version=attempt.version,
                attempt_status=attempt.status,
                availability_factor=min(factors),
                existing_appointment_id=existing.id if existing is not None else None,
                existing_appointment_version=(existing.version if existing is not None else None),
                existing_slot_id=existing.slot_id if existing is not None else None,
                existing_room_id=existing.room_id if existing is not None else None,
            )
        )

    fixed = _load_fixed_appointments(
        session,
        call=call,
        slots=slots,
        excluded_ids=target_existing_ids,
    )
    if call.status != RecordStatus.ACTIVE.value:
        diagnostics.extend(
            _diagnostic(
                "SCHEDULING_CONFIGURATION",
                target=target,
                message="The defence call is no longer active.",
                blocking_rules=("CALL_INACTIVE",),
            )
            for target in targets
        )
    if not slots:
        diagnostics.extend(
            _diagnostic(
                "NO_SLOT",
                target=target,
                message="The defence call has no generated slots.",
                blocking_rules=("NO_SLOT",),
            )
            for target in targets
        )
    elif not rooms:
        diagnostics.extend(
            _diagnostic(
                "NO_ROOM",
                target=target,
                message="The defence call has no active room.",
                blocking_rules=("NO_ROOM",),
            )
            for target in targets
        )
    elif all((room.id, slot.id) in blackouts for room in rooms for slot in slots):
        diagnostics.extend(
            _diagnostic(
                "NO_ROOM_SLOT",
                target=target,
                message="No usable slot and room pair remains for the call.",
                blocking_rules=("NO_ROOM_SLOT",),
            )
            for target in targets
        )

    availability_snapshot = tuple(
        {
            "teacher_id": exclusion.teacher_id,
            "exclusion_id": exclusion.id,
            "term_id": exclusion.term_id,
            "call_id": exclusion.defence_call_id,
            "capacity_factor": exclusion.capacity_factor,
        }
        for exclusion in committee_repository.list_active_exclusions(
            session,
            teacher_ids={
                teacher_id for target in targets for teacher_id in target.committee_member_ids
            },
            term_ids={run.term_id},
        )
        if exclusion.defence_call_id in (None, call.id)
    )

    snapshot = SchedulingSnapshot(
        run_id=run.id,
        call_id=call.id,
        term_id=run.term_id,
        snapshot_at=current,
        timezone=timezone,
        call_version=call.version,
        call_status=call.status,
        pattern_id=pattern.id if pattern is not None else "",
        pattern_version=pattern.version if pattern is not None else 0,
        parameters=parameters,
        targets=tuple(targets),
        slots=slots,
        rooms=rooms,
        teacher_statuses=tuple(sorted(teacher_statuses.items())),
        blackouts=blackouts,
        fixed_appointments=fixed,
        availability_snapshot=availability_snapshot,
        diagnostics=tuple(diagnostics),
        fingerprint="",
    )
    return replace(snapshot, fingerprint=_fingerprint(snapshot))


def _load_targets(session: Session, run: SchedulingRun) -> list[dict[str, str]]:
    try:
        raw = json.loads(run.targets_json)
    except (TypeError, json.JSONDecodeError) as exc:
        raise SchedulingPlannerError("MODEL_INVALID", "The run targets are invalid.") from exc
    if not isinstance(raw, list):
        raise SchedulingPlannerError("MODEL_INVALID", "The run targets are invalid.")
    targets: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            raise SchedulingPlannerError("MODEL_INVALID", "The run targets are invalid.")
        attempt_id = item.get("attempt_id")
        thesis_id = item.get("thesis_id")
        if not isinstance(attempt_id, str) or not isinstance(thesis_id, str):
            raise SchedulingPlannerError("MODEL_INVALID", "The run targets are invalid.")
        targets.append({"attempt_id": attempt_id, "thesis_id": thesis_id})
    if not targets:
        raise SchedulingPlannerError("MODEL_INVALID", "The run has no targets.")
    return targets


def _load_fixed_appointments(
    session: Session,
    *,
    call: DefenceCall,
    slots: tuple[SchedulingPlanSlot, ...],
    excluded_ids: set[str],
) -> tuple[SnapshotFixedAppointment, ...]:
    active_states = _ACTIVE_APPOINTMENT_STATES
    appointments: list[tuple[DefenceAppointment, DefenceSlot, bool]] = []
    same_call_rows = list(
        session.scalars(
            select(DefenceAppointment).where(
                DefenceAppointment.call_id == call.id,
                DefenceAppointment.state.in_(active_states),
            )
        ).all()
    )
    for appointment in same_call_rows:
        if appointment.id in excluded_ids:
            continue
        slot = session.get(DefenceSlot, appointment.slot_id)
        if slot is not None:
            appointments.append((appointment, slot, True))
    other_rows = session.execute(
        select(DefenceAppointment, DefenceSlot)
        .join(DefenceSlot, DefenceSlot.id == DefenceAppointment.slot_id)
        .where(
            DefenceAppointment.call_id != call.id,
            DefenceAppointment.state.in_(active_states),
            DefenceSlot.slot_date >= call.defence_starts_on,
            DefenceSlot.slot_date <= call.defence_ends_on,
        )
    ).all()
    for appointment, slot in other_rows:
        if not any(
            _overlaps_slot(
                plan_slot,
                slot_date=slot.slot_date,
                start_time=slot.start_time,
                end_time=slot.end_time,
            )
            for plan_slot in slots
        ):
            continue
        appointments.append((appointment, slot, False))

    appointments.sort(key=lambda item: item[0].id)
    fixed: list[SnapshotFixedAppointment] = []
    for appointment, slot, same_call in appointments:
        committee = session.get(Committee, appointment.committee_id)
        members = _members_for_committee(session, committee.id) if committee else []
        attempt = session.get(ThesisAttempt, appointment.attempt_id)
        supervisor_ids = (
            committee_repository.thesis_supervisor_teacher_ids(
                session,
                attempt.thesis_id,
            )
            if attempt is not None
            else set()
        )
        fixed.append(
            SnapshotFixedAppointment(
                appointment_id=appointment.id,
                attempt_id=appointment.attempt_id,
                slot_id=slot.id if same_call else None,
                slot_date=slot.slot_date,
                start_time=slot.start_time,
                end_time=slot.end_time,
                room_id=appointment.room_id,
                committee_member_ids=tuple(member.teacher_id for member in members),
                supervisor_teacher_ids=tuple(sorted(supervisor_ids)),
                same_call=same_call,
                state=appointment.state,
                version=appointment.version,
            )
        )
    return tuple(fixed)


def _parameters(run: SchedulingRun) -> SchedulingPlanParameters:
    try:
        raw = json.loads(run.parameters_json)
    except (TypeError, json.JSONDecodeError):
        raw = {}
    if not isinstance(raw, dict):
        raw = {}
    return SchedulingPlanParameters(
        policy_version=str(raw.get("policy_version") or SCHEDULING_POLICY_VERSION),
        consecutive_service_limit=int(
            raw.get("consecutive_service_limit") or effective_consecutive_service_limit(None)
        ),
        solver_time_limit_seconds=int(
            raw.get("solver_time_limit_seconds") or effective_solver_time_limit(None)
        ),
        max_simultaneous_defences=(
            int(raw["max_simultaneous_defences"])
            if raw.get("max_simultaneous_defences") is not None
            else None
        ),
        seed=int(raw.get("solver_seed") or SCHEDULING_SOLVER_SEED),
        workers=int(raw.get("solver_workers") or SCHEDULING_SOLVER_WORKERS),
        relative_gap_limit=float(raw.get("relative_gap_limit") or SCHEDULING_RELATIVE_GAP_LIMIT),
    )


def _plan_assignments(result: SchedulingPlanResult) -> dict[str, SchedulingPlanAssignment]:
    return {assignment.attempt_id: assignment for assignment in result.assignments}


def _validate_assignments(
    snapshot: SchedulingSnapshot,
    result: SchedulingPlanResult,
) -> None:
    assignments = _plan_assignments(result)
    if len(assignments) != len(snapshot.targets) or len(result.assignments) != len(
        snapshot.targets
    ):
        raise SchedulingPlannerError(
            "MODEL_INVALID",
            "The solver returned an incomplete schedule.",
        )
    slots = {slot.id: slot for slot in snapshot.slots}
    rooms = {room.id: room for room in snapshot.rooms}
    room_slot: dict[tuple[str, str], int] = {}
    teacher_slot: dict[tuple[str, str], int] = {}
    k_slots: dict[tuple[str, str], int] = {}
    for target in snapshot.targets:
        assignment = assignments.get(target.attempt_id)
        if assignment is None:
            raise SchedulingPlannerError(
                "MODEL_INVALID",
                "The solver omitted a target.",
            )
        slot = slots.get(assignment.slot_id)
        room = rooms.get(assignment.room_id)
        if slot is None or room is None:
            raise SchedulingPlannerError(
                "MODEL_INVALID",
                "The solver returned an unknown slot or room.",
            )
        if (room.id, slot.id) in snapshot.blackouts:
            raise SchedulingPlannerError(
                "MODEL_INVALID",
                "The solver returned a blacked-out slot.",
            )
        room_slot[(slot.id, room.id)] = room_slot.get((slot.id, room.id), 0) + 1
        for teacher_id in (
            *target.committee_member_ids,
            *target.supervisor_teacher_ids,
        ):
            key = (slot.id, teacher_id)
            teacher_slot[key] = teacher_slot.get(key, 0) + 1
        for teacher_id in target.committee_member_ids:
            k_slots[(slot.slot_date.isoformat(), teacher_id)] = (
                k_slots.get((slot.slot_date.isoformat(), teacher_id), 0) + 1
            )
    for (slot_id, room_id), count in room_slot.items():
        room = rooms[room_id]
        fixed = sum(
            1
            for fixed in snapshot.fixed_appointments
            if fixed.room_id == room_id
            and _overlaps_slot(
                slots[slot_id],
                slot_date=fixed.slot_date,
                start_time=fixed.start_time,
                end_time=fixed.end_time,
            )
        )
        if count + fixed > room.capacity:
            raise SchedulingPlannerError(
                "MODEL_INVALID",
                "The solver exceeded a room capacity.",
            )
    for (slot_id, teacher_id), count in teacher_slot.items():
        fixed = sum(
            1
            for fixed in snapshot.fixed_appointments
            if teacher_id in (*fixed.committee_member_ids, *fixed.supervisor_teacher_ids)
            and _overlaps_slot(
                slots[slot_id],
                slot_date=fixed.slot_date,
                start_time=fixed.start_time,
                end_time=fixed.end_time,
            )
        )
        if count + fixed > 1:
            raise SchedulingPlannerError(
                "MODEL_INVALID",
                "The solver double-booked a teacher.",
            )
    k_limit = snapshot.parameters.consecutive_service_limit
    dates: dict[str, list[SchedulingPlanSlot]] = {}
    for slot in snapshot.slots:
        dates.setdefault(slot.slot_date.isoformat(), []).append(slot)
    for _date_key, date_slots in dates.items():
        ordered = sorted(date_slots, key=lambda item: item.start_time)
        k_teachers = {
            teacher for target in snapshot.targets for teacher in target.committee_member_ids
        }
        k_teachers.update(
            teacher
            for fixed in snapshot.fixed_appointments
            if fixed.same_call
            for teacher in fixed.committee_member_ids
        )
        for teacher_id in k_teachers:
            for index in range(0, max(0, len(ordered) - k_limit)):
                window = ordered[index : index + k_limit + 1]
                count = sum(
                    1
                    for target in snapshot.targets
                    if teacher_id in target.committee_member_ids
                    and assignments[target.attempt_id].slot_id in {slot.id for slot in window}
                )
                fixed = sum(
                    1
                    for fixed in snapshot.fixed_appointments
                    if fixed.same_call
                    and teacher_id in fixed.committee_member_ids
                    and fixed.slot_id in {slot.id for slot in window}
                )
                if count + fixed > k_limit:
                    raise SchedulingPlannerError(
                        "MODEL_INVALID",
                        "The solver exceeded the consecutive-service limit.",
                    )
    if snapshot.parameters.max_simultaneous_defences is not None:
        per_slot: dict[str, int] = {}
        for target in snapshot.targets:
            slot_id = assignments[target.attempt_id].slot_id
            per_slot[slot_id] = per_slot.get(slot_id, 0) + 1
        for slot_id, count in per_slot.items():
            fixed = sum(
                1
                for fixed in snapshot.fixed_appointments
                if fixed.same_call and fixed.slot_id == slot_id
            )
            if count + fixed > snapshot.parameters.max_simultaneous_defences:
                raise SchedulingPlannerError(
                    "MODEL_INVALID",
                    "The solver exceeded the call concurrency cap.",
                )


@dataclass(frozen=True)
class SchedulingExecutionResult:
    run_id: str
    status: str
    solver_status: str | None
    assigned_count: int
    diagnostic_count: int


class SchedulingExecutor:
    """Run one claimed scheduling job and persist its complete plan atomically."""

    def __init__(
        self,
        database: Database,
        *,
        planner: SchedulingPlanner | None = None,
        timezone: str = "Europe/Andorra",
    ) -> None:
        self.database = database
        self.planner = planner or CpSatSchedulingPlanner()
        self.timezone = timezone

    def execute(
        self,
        run_id: str,
        *,
        worker_id: str,
        now: datetime | None = None,
    ) -> SchedulingExecutionResult:
        current = now or utc_now()
        with self.database.read_session() as session:
            run = repository.get_run(session, run_id)
            if run is None:
                raise SchedulingPlannerError("MODEL_INVALID", "The scheduling run does not exist.")
            snapshot = _load_snapshot(
                session,
                run,
                now=current,
                timezone=self.timezone,
            )

        if snapshot.has_diagnostics:
            return self._persist_terminal(
                snapshot,
                worker_id=worker_id,
                status=SchedulingRunStatus.INFEASIBLE,
                result=None,
                diagnostics=snapshot.diagnostics,
                now=current,
            )
        if not snapshot.targets:
            return self._persist_terminal(
                snapshot,
                worker_id=worker_id,
                status=SchedulingRunStatus.INFEASIBLE,
                result=None,
                diagnostics=(
                    _diagnostic(
                        "SCHEDULING_INFEASIBLE",
                        message="The run has no schedulable targets.",
                        blocking_rules=("SCHEDULING_INFEASIBLE",),
                    ),
                ),
                now=current,
            )

        try:
            result = self.planner.plan(snapshot.planner_request())
        except SchedulingPlannerError:
            raise

        if result.status is SchedulingSolverStatus.INFEASIBLE:
            return self._persist_terminal(
                snapshot,
                worker_id=worker_id,
                status=SchedulingRunStatus.INFEASIBLE,
                result=result,
                diagnostics=result.diagnostics,
                now=current,
            )
        if result.status is SchedulingSolverStatus.UNKNOWN:
            return self._persist_terminal(
                snapshot,
                worker_id=worker_id,
                status=SchedulingRunStatus.UNKNOWN,
                result=result,
                diagnostics=result.diagnostics,
                now=current,
            )
        _validate_assignments(snapshot, result)
        return self._persist_plan(
            snapshot,
            worker_id=worker_id,
            result=result,
            now=current,
        )

    def _persist_plan(
        self,
        snapshot: SchedulingSnapshot,
        *,
        worker_id: str,
        result: SchedulingPlanResult,
        now: datetime,
    ) -> SchedulingExecutionResult:
        with self.database.write_session() as session:
            run = self._owned_run(session, snapshot.run_id, worker_id=worker_id, now=now)
            self._verify_fingerprint(session, run, snapshot)
            assignments = _plan_assignments(result)
            created = 0
            changed = 0
            plan: list[dict[str, Any]] = []
            for target in snapshot.targets:
                assignment = assignments[target.attempt_id]
                previous_id = target.existing_appointment_id
                if previous_id is not None:
                    previous = session.get(DefenceAppointment, previous_id)
                    if previous is None:
                        raise SchedulingPlannerError(
                            "MODEL_INVALID",
                            "An existing provisional appointment disappeared.",
                        )
                    if (
                        previous.slot_id == assignment.slot_id
                        and previous.room_id == assignment.room_id
                    ):
                        appointment = previous
                    else:
                        previous.state = DefenceAppointmentState.SUPERSEDED.value
                        previous.updated_at = now
                        session.flush()
                        appointment = self._new_provisional(
                            snapshot,
                            target,
                            assignment,
                            run_id=run.id,
                            now=now,
                        )
                        session.add(appointment)
                        session.flush()
                        previous.superseded_by_id = appointment.id
                        changed += 1
                        created += 1
                        record_audit(
                            session,
                            action="defence.appointment.superseded",
                            entity_type="defence_appointment",
                            entity_id=previous.id,
                            after={
                                "superseded_by_id": appointment.id,
                                "run_id": run.id,
                            },
                        )
                        record_audit(
                            session,
                            action="defence.appointment.created",
                            entity_type="defence_appointment",
                            entity_id=appointment.id,
                            after={
                                "run_id": run.id,
                                "attempt_id": target.attempt_id,
                                "slot_id": assignment.slot_id,
                                "room_id": assignment.room_id,
                            },
                        )
                else:
                    appointment = self._new_provisional(
                        snapshot,
                        target,
                        assignment,
                        run_id=run.id,
                        now=now,
                    )
                    session.add(appointment)
                    session.flush()
                    created += 1
                    record_audit(
                        session,
                        action="defence.appointment.created",
                        entity_type="defence_appointment",
                        entity_id=appointment.id,
                        after={
                            "run_id": run.id,
                            "attempt_id": target.attempt_id,
                            "slot_id": assignment.slot_id,
                            "room_id": assignment.room_id,
                        },
                    )
                plan.append(
                    {
                        "attempt_id": target.attempt_id,
                        "thesis_id": target.thesis_id,
                        "committee_id": target.committee_id,
                        "appointment_id": appointment.id,
                        "slot_id": assignment.slot_id,
                        "room_id": assignment.room_id,
                        "previous_appointment_id": previous_id,
                        "changed": assignment.changed,
                    }
                )
            run.status = SchedulingRunStatus.COMPLETED.value
            run.solver_status = result.status.value
            run.parameters_json = _updated_parameters(run.parameters_json, result)
            run.slot_snapshot_json = snapshot.slot_snapshot_json()
            run.room_snapshot_json = snapshot.room_snapshot_json()
            run.blackout_snapshot_json = snapshot.blackout_snapshot_json()
            run.availability_snapshot_json = snapshot.availability_snapshot_json()
            run.fixed_appointments_snapshot_json = snapshot.fixed_appointments_snapshot_json()
            run.plan_snapshot_json = _json(plan)
            run.diagnostics_json = "[]"
            run.target_count = snapshot.target_count
            run.assigned_count = len(plan)
            run.created_count = created
            run.changed_count = changed
            run.diagnostic_count = 0
            run.objective_value = result.objective_value
            run.input_fingerprint = snapshot.fingerprint
            run.error_code = None
            run.error_message = None
            run.completed_at = now
            run.claimed_by = None
            run.lease_expires_at = None
            record_audit(
                session,
                action="scheduling.run.completed",
                entity_type="scheduling_run",
                entity_id=run.id,
                after={
                    "status": run.status,
                    "solver_status": run.solver_status,
                    "target_count": run.target_count,
                    "assigned_count": run.assigned_count,
                    "created_count": created,
                    "changed_count": changed,
                    "solve_seconds": result.solve_seconds,
                },
            )
            session.flush()
            return SchedulingExecutionResult(
                run_id=run.id,
                status=run.status,
                solver_status=run.solver_status,
                assigned_count=run.assigned_count,
                diagnostic_count=0,
            )

    def _persist_terminal(
        self,
        snapshot: SchedulingSnapshot,
        *,
        worker_id: str,
        status: SchedulingRunStatus,
        result: SchedulingPlanResult | None,
        diagnostics: tuple[SchedulingPlanDiagnostic, ...],
        now: datetime,
    ) -> SchedulingExecutionResult:
        with self.database.write_session() as session:
            run = self._owned_run(session, snapshot.run_id, worker_id=worker_id, now=now)
            self._verify_fingerprint(session, run, snapshot)
            run.status = status.value
            run.solver_status = (
                result.status.value
                if result is not None
                else (
                    SchedulingSolverStatus.INFEASIBLE.value
                    if status is SchedulingRunStatus.INFEASIBLE
                    else SchedulingSolverStatus.UNKNOWN.value
                )
            )
            run.parameters_json = (
                _updated_parameters(run.parameters_json, result)
                if result is not None
                else run.parameters_json
            )
            run.slot_snapshot_json = snapshot.slot_snapshot_json()
            run.room_snapshot_json = snapshot.room_snapshot_json()
            run.blackout_snapshot_json = snapshot.blackout_snapshot_json()
            run.availability_snapshot_json = snapshot.availability_snapshot_json()
            run.fixed_appointments_snapshot_json = snapshot.fixed_appointments_snapshot_json()
            run.plan_snapshot_json = "[]"
            run.diagnostics_json = _diagnostics_json(diagnostics)
            run.assigned_count = 0
            run.created_count = 0
            run.changed_count = 0
            run.diagnostic_count = len(diagnostics)
            run.objective_value = result.objective_value if result is not None else None
            run.input_fingerprint = snapshot.fingerprint
            run.error_code = None
            run.error_message = None
            run.completed_at = now
            run.claimed_by = None
            run.lease_expires_at = None
            if diagnostics:
                self._create_reconciliation_task(
                    session, run=run, snapshot=snapshot, diagnostics=diagnostics
                )
            record_audit(
                session,
                action="scheduling.run.completed",
                entity_type="scheduling_run",
                entity_id=run.id,
                after={
                    "status": run.status,
                    "solver_status": run.solver_status,
                    "target_count": run.target_count,
                    "diagnostic_count": run.diagnostic_count,
                },
            )
            session.flush()
            return SchedulingExecutionResult(
                run_id=run.id,
                status=run.status,
                solver_status=run.solver_status,
                assigned_count=0,
                diagnostic_count=run.diagnostic_count,
            )

    @staticmethod
    def _new_provisional(
        snapshot: SchedulingSnapshot,
        target: SnapshotTarget,
        assignment: SchedulingPlanAssignment,
        *,
        run_id: str,
        now: datetime,
    ) -> DefenceAppointment:
        return DefenceAppointment(
            attempt_id=target.attempt_id,
            committee_id=target.committee_id,
            call_id=snapshot.call_id,
            slot_id=assignment.slot_id,
            room_id=assignment.room_id,
            run_id=run_id,
            state=DefenceAppointmentState.PROVISIONAL.value,
            source="SCHEDULING_RUN",
            pinned=False,
            created_at=now,
            updated_at=now,
        )

    def _owned_run(
        self,
        session: Session,
        run_id: str,
        *,
        worker_id: str,
        now: datetime,
    ) -> SchedulingRun:
        run = repository.get_run(session, run_id)
        if (
            run is None
            or run.status != SchedulingRunStatus.RUNNING.value
            or run.claimed_by != worker_id
            or run.lease_expires_at is None
            or run.lease_expires_at < now
        ):
            raise LeaseLostError("The scheduling run lease was lost.")
        return run

    @staticmethod
    def _verify_fingerprint(
        session: Session,
        run: SchedulingRun,
        snapshot: SchedulingSnapshot,
    ) -> None:
        current = _load_snapshot(
            session,
            run,
            now=snapshot.snapshot_at,
            timezone=snapshot.timezone,
        )
        if current.fingerprint != snapshot.fingerprint:
            raise StaleSnapshotError("The scheduling inputs changed before commit.")

    @staticmethod
    def _create_reconciliation_task(
        session: Session,
        *,
        run: SchedulingRun,
        snapshot: SchedulingSnapshot,
        diagnostics: tuple[SchedulingPlanDiagnostic, ...],
    ) -> None:
        task = RegistrarTask(
            task_type=RegistrarTaskType.RECONCILIATION.value,
            status=RegistrarTaskStatus.PENDING.value,
            dedupe_key=f"scheduling-run:{run.id}",
            notes="Scheduling run needs clerk reconciliation.",
        )
        session.add(task)
        session.flush()
        targets = {target.attempt_id: target for target in snapshot.targets}
        for diagnostic in diagnostics:
            target = targets.get(diagnostic.attempt_id or "")
            create_task_item_in_transaction(
                session,
                task,
                item_type=RegistrarTaskItemType.RECONCILIATION,
                external_reference=(f"scheduling-run:{run.id}:attempt:{diagnostic.attempt_id}"),
                thesis_id=diagnostic.thesis_id,
                student_id=target.student_id if target is not None else None,
                term_id=run.term_id,
                call_id=run.call_id,
                error_code=diagnostic.code,
                error_message=diagnostic.message,
                actor_user_id=None,
                request_id=None,
                ip_address=None,
            )
        record_audit(
            session,
            action="scheduling.diagnostics.created",
            entity_type="scheduling_run",
            entity_id=run.id,
            after={"task_id": task.id, "diagnostic_count": len(diagnostics)},
        )


def _diagnostics_json(diagnostics: tuple[SchedulingPlanDiagnostic, ...]) -> str:
    return _json(
        [
            {
                "code": diagnostic.code,
                "attempt_id": diagnostic.attempt_id,
                "thesis_id": diagnostic.thesis_id,
                "message": diagnostic.message,
                "blocking_rules": list(diagnostic.blocking_rules),
            }
            for diagnostic in diagnostics
        ]
    )


def _updated_parameters(
    parameters_json: str,
    result: SchedulingPlanResult,
) -> str:
    try:
        current = json.loads(parameters_json)
    except (TypeError, json.JSONDecodeError):
        current = {}
    if not isinstance(current, dict):
        current = {}
    current.update(
        {
            "solver_name": result.solver_name,
            "solver_version": result.solver_version,
            "solve_seconds": result.solve_seconds,
            "stage_objectives": result.stage_objectives,
        }
    )
    return _json(current)
