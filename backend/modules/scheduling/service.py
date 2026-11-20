"""Scheduling run creation, run reads, and the call appointment schedule."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import date, time
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.committees import repository as committee_repository
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.overview import overview_access
from backend.modules.identity.roles import Permission, Role
from backend.modules.notifications.templates import (
    DEFENCE_APPOINTMENT_CANCELLED_TEMPLATE,
    DEFENCE_APPOINTMENT_CONFIRMED_TEMPLATE,
    DEFENCE_APPOINTMENT_RESCHEDULED_TEMPLATE,
)
from backend.modules.notifications.workflow import (
    notify,
    recipient_for_external,
    recipient_for_student,
    recipient_for_teacher,
)
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Teacher
from backend.modules.reference import repository as reference_repository
from backend.modules.reference.models import (
    DefenceCall,
    DefenceSlot,
    Room,
    RoomBlackout,
    Term,
)
from backend.modules.scheduling import repository
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.scheduling.policy import (
    SCHEDULABLE_ATTEMPT_STATUSES,
    SCHEDULING_MAX_ATTEMPTS,
    SCHEDULING_OBJECTIVE_STAGES,
    SCHEDULING_POLICY_VERSION,
    SCHEDULING_RELATIVE_GAP_LIMIT,
    SCHEDULING_SOLVER_SEED,
    SCHEDULING_SOLVER_WORKERS,
    effective_consecutive_service_limit,
    effective_solver_time_limit,
)
from backend.modules.scheduling.schemas import (
    AppointmentCancel,
    AppointmentConfirm,
    AppointmentMove,
    AppointmentReschedule,
    DefenceAppointmentList,
    DefenceAppointmentRead,
    SchedulingDiagnosticRead,
    SchedulingRunConfirm,
    SchedulingRunCreate,
    SchedulingRunRead,
)
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.platform.problems import forbidden as _forbidden
from backend.platform.problems import not_found as _not_found
from backend.platform.problems import problem as _problem
from backend.platform.problems import stale as _stale
from backend.shared.domain import (
    DefenceAppointmentSource,
    DefenceAppointmentState,
    DefenceCallKind,
    RecordStatus,
    SchedulingRunScope,
    SchedulingRunStatus,
    SchedulingRunTrigger,
    SchedulingSolverStatus,
    ThesisAttemptEnrolmentSource,
)
from backend.shared.time import utc_now


def _json_dict(value: str) -> dict[str, Any]:
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _json_list(value: str) -> list[Any]:
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return []
    return parsed if isinstance(parsed, list) else []


@dataclass(frozen=True)
class _Booking:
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


def _overlaps(booking: _Booking, slot: DefenceSlot) -> bool:
    return (
        booking.slot_date == slot.slot_date
        and booking.start_time < slot.end_time
        and slot.start_time < booking.end_time
    )


def _booking_for(
    session: Session,
    appointment: DefenceAppointment,
    *,
    slot: DefenceSlot | None = None,
    room_id: str | None = None,
    state: str | None = None,
) -> _Booking:
    current_slot = slot or session.get(DefenceSlot, appointment.slot_id)
    if current_slot is None:
        raise _not_found("The defence slot does not exist.")
    attempt = session.get(ThesisAttempt, appointment.attempt_id)
    if attempt is None:
        raise _not_found("The enrolment attempt does not exist.")
    members = committee_repository.list_members(session, appointment.committee_id)
    return _Booking(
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


def _load_bookings(
    session: Session,
    *,
    states: tuple[str, ...],
    exclude_ids: set[str] | None = None,
) -> list[_Booking]:
    rows = session.scalars(
        select(DefenceAppointment).where(DefenceAppointment.state.in_(states))
    ).all()
    ignored = exclude_ids or set()
    return [
        _booking_for(session, appointment) for appointment in rows if appointment.id not in ignored
    ]


def _availability_factors(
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


def _appointment_rules_error(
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


def _validate_candidates(
    session: Session,
    *,
    call: DefenceCall,
    candidates: list[_Booking],
    existing_bookings: list[_Booking],
    ignored_ids: set[str],
) -> dict[str, tuple[str, ...]]:
    all_bookings = [*existing_bookings, *candidates]
    candidate_ids = {candidate.appointment_id for candidate in candidates}
    call_slots = repository.list_slots_for_call(session, call.id)
    slots_by_date: dict[date, list[DefenceSlot]] = {}
    for call_slot in call_slots:
        slots_by_date.setdefault(call_slot.slot_date, []).append(call_slot)
    k_limit = effective_consecutive_service_limit(call.consecutive_service_limit)
    results: dict[str, tuple[str, ...]] = {}

    for candidate in candidates:
        rules: set[str] = set()
        attempt = session.get(ThesisAttempt, candidate.attempt_id)
        if attempt is None or attempt.status not in SCHEDULABLE_ATTEMPT_STATUSES:
            rules.add("TARGET_NOT_SCHEDULABLE")
        else:
            active = repository.active_appointment_for_attempt(session, attempt.id)
            if (
                active is not None
                and active.id not in candidate_ids
                and active.id not in ignored_ids
            ):
                rules.add("ACTIVE_APPOINTMENT_CONFLICT")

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
        supervisor_ids = (
            committee_repository.thesis_supervisor_teacher_ids(
                session,
                attempt.thesis_id,
            )
            if attempt is not None
            else set()
        )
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
            factors = _availability_factors(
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
                if booking.room_id == candidate.room_id and _overlaps(booking, slot)
            )
            if room_count > room.concurrent_defences:
                rules.add("ROOM_CAPACITY")
            if call.max_simultaneous_defences is not None:
                call_count = sum(
                    1
                    for booking in all_bookings
                    if booking.call_id == call.id and _overlaps(booking, slot)
                )
                if call_count > call.max_simultaneous_defences:
                    rules.add("CALL_CAPACITY")

            for teacher_id in candidate.committee_member_ids:
                conflicts = sum(
                    1
                    for booking in all_bookings
                    if teacher_id in booking.committee_member_ids and _overlaps(booking, slot)
                )
                if conflicts > 1:
                    rules.add("COMMITTEE_CONFLICT")
            for teacher_id in candidate.supervisor_teacher_ids:
                conflicts = sum(
                    1
                    for booking in all_bookings
                    if teacher_id
                    in (*booking.committee_member_ids, *booking.supervisor_teacher_ids)
                    and _overlaps(booking, slot)
                )
                if conflicts > 1:
                    rules.add("SUPERVISOR_CONFLICT")

            for teacher_id in candidate.committee_member_ids:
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

        results[candidate.appointment_id] = tuple(sorted(rules))
    return results


def _room_candidates(
    session: Session,
    *,
    call: DefenceCall,
    old: _Booking,
    target_slot: DefenceSlot,
    existing_bookings: list[_Booking],
    target_state: str,
) -> tuple[Room, _Booking]:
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
                if booking.room_id == room.id and _overlaps(booking, target_slot)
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
        rules = _validate_candidates(
            session,
            call=call,
            candidates=[candidate],
            existing_bookings=existing_bookings,
            ignored_ids={old.appointment_id},
        ).get("", ())
        if not rules:
            return room, candidate
        last_rules = rules or last_rules
    raise _appointment_rules_error(
        ErrorCode.APPOINTMENT_CONSTRAINT_VIOLATED,
        last_rules,
        "No room can host the appointment in the selected slot.",
    )


def _notify_appointment(
    session: Session,
    *,
    actor: Actor,
    context: RequestContext,
    appointment: DefenceAppointment,
    template: Any,
    previous: _Booking | None = None,
    reason: str | None = None,
) -> None:
    attempt = session.get(ThesisAttempt, appointment.attempt_id)
    if attempt is None:
        return
    thesis = session.get(Thesis, attempt.thesis_id)
    call = session.get(DefenceCall, appointment.call_id)
    slot = session.get(DefenceSlot, appointment.slot_id)
    room = session.get(Room, appointment.room_id)
    if thesis is None or call is None or slot is None or room is None:
        return

    variables: dict[str, str] = {
        "thesis_title": thesis.title,
        "call_name": call.name,
        "defence_date": slot.slot_date.isoformat(),
        "start_time": slot.start_time.strftime("%H:%M"),
        "end_time": slot.end_time.strftime("%H:%M"),
        "room_name": room.name,
        "reason": reason or "",
    }
    if previous is not None:
        previous_room = session.get(Room, previous.room_id)
        variables.update(
            {
                "previous_defence_date": previous.slot_date.isoformat(),
                "previous_start_time": previous.start_time.strftime("%H:%M"),
                "previous_end_time": previous.end_time.strftime("%H:%M"),
                "previous_room_name": (previous_room.name if previous_room is not None else ""),
            }
        )

    recipients: dict[str, Any] = {}

    def add(recipient: Any) -> None:
        if recipient is not None:
            recipients.setdefault(recipient.person_id, recipient)

    add(recipient_for_student(session, attempt.student_id))
    for member in committee_repository.list_members(session, appointment.committee_id):
        add(recipient_for_teacher(session, member.teacher_id))
    for supervisor in session.scalars(
        select(ThesisSupervisor).where(ThesisSupervisor.thesis_id == attempt.thesis_id)
    ).all():
        if supervisor.teacher_id is not None:
            add(recipient_for_teacher(session, supervisor.teacher_id))
        elif supervisor.external_person_id is not None:
            add(recipient_for_external(session, supervisor.external_person_id))

    for person_id, recipient in recipients.items():
        notify(
            session,
            recipient=recipient,
            template=template,
            variables=variables,
            dedupe_key=f"{template.key}:{appointment.id}:{person_id}",
            aggregate_type="defence_appointment",
            aggregate_id=appointment.id,
            request_id=context.request_id,
            exclude_person_id=actor.user.person_id,
        )


def _plan_appointment_ids(run: SchedulingRun) -> list[str]:
    ids: list[str] = []
    for item in _json_list(run.plan_snapshot_json):
        if isinstance(item, dict):
            value = item.get("appointment_id")
            if isinstance(value, str):
                ids.append(value)
    return ids


class SchedulingService:
    """Application boundary for scheduling runs and appointment reads."""

    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def _require(actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _forbidden()

    @staticmethod
    def _guard_no_active_run(session: Session, call_id: str) -> None:
        if repository.active_run_for_call(session, call_id) is not None:
            raise _problem(
                409,
                ErrorCode.SCHEDULING_RUN_IN_PROGRESS,
                "A scheduling run is pending or running for this call.",
            )

    @staticmethod
    def _parameters(call: DefenceCall) -> dict[str, Any]:
        return {
            "policy_version": SCHEDULING_POLICY_VERSION,
            "solver_name": "OR-Tools CP-SAT",
            "solver_version": None,
            "solver_workers": SCHEDULING_SOLVER_WORKERS,
            "solver_seed": SCHEDULING_SOLVER_SEED,
            "relative_gap_limit": SCHEDULING_RELATIVE_GAP_LIMIT,
            "consecutive_service_limit": effective_consecutive_service_limit(
                call.consecutive_service_limit
            ),
            "solver_time_limit_seconds": effective_solver_time_limit(
                call.solver_time_limit_seconds
            ),
            "max_simultaneous_defences": call.max_simultaneous_defences,
            "objective_stages": list(SCHEDULING_OBJECTIVE_STAGES),
            "max_attempts": SCHEDULING_MAX_ATTEMPTS,
        }

    @staticmethod
    def _validate_call_configuration(session: Session, call: DefenceCall) -> None:
        if call.status != RecordStatus.ACTIVE.value:
            raise _problem(
                409,
                ErrorCode.SCHEDULING_CONFIGURATION,
                "The defence call is not active.",
            )
        pattern = reference_repository.get_slot_pattern(session, call.id)
        slots = repository.list_slots_for_call(session, call.id)
        rooms = repository.list_active_rooms(session)
        if pattern is None or not slots:
            raise _problem(
                409,
                ErrorCode.SCHEDULING_CONFIGURATION,
                "The defence call has no generated slots.",
            )
        if not rooms:
            raise _problem(
                409,
                ErrorCode.SCHEDULING_CONFIGURATION,
                "The defence call has no active room.",
            )
        blackouts = {
            (row.room_id, row.slot_id)
            for row in repository.list_blackouts_for_call(session, call.id)
        }
        if not any((room.id, slot.id) not in blackouts for room in rooms for slot in slots):
            raise _problem(
                409,
                ErrorCode.SCHEDULING_CONFIGURATION,
                "The defence call has no usable slot and room pair.",
            )

    def _select_targets(
        self,
        session: Session,
        call: DefenceCall,
        payload: SchedulingRunCreate,
    ) -> list[ThesisAttempt]:
        scope = payload.scope
        trigger = payload.trigger

        if scope is SchedulingRunScope.CALL:
            if trigger is not SchedulingRunTrigger.MAIN or payload.attempt_id is not None:
                raise _problem(
                    422,
                    ErrorCode.SCHEDULING_TRIGGER_INVALID,
                    "A call-scoped run requires the MAIN trigger and no attempt.",
                )
            attempts = repository.schedulable_attempts_for_call(session, call.id)
            latest = repository.latest_appointments_for_attempts(
                session,
                [attempt.id for attempt in attempts],
            )
            targets = [
                attempt
                for attempt in attempts
                if attempt.id not in latest
                or latest[attempt.id].state == DefenceAppointmentState.PROVISIONAL.value
            ]
            if not targets:
                raise _problem(
                    409,
                    ErrorCode.SCHEDULING_NO_TARGETS,
                    "The defence call has no schedulable target.",
                )
            return targets

        if payload.attempt_id is None or trigger is SchedulingRunTrigger.MAIN:
            raise _problem(
                422,
                ErrorCode.SCHEDULING_TRIGGER_INVALID,
                "A single-attempt run requires an attempt and a late or additional trigger.",
            )
        attempt = session.get(ThesisAttempt, payload.attempt_id)
        if attempt is None or attempt.call_id != call.id:
            raise _problem(
                422,
                ErrorCode.SCHEDULING_TRIGGER_INVALID,
                "The enrolment attempt does not belong to this defence call.",
            )
        if attempt.status not in SCHEDULABLE_ATTEMPT_STATUSES:
            raise _problem(
                409,
                ErrorCode.SCHEDULING_NO_TARGETS,
                "The enrolment attempt is not schedulable.",
            )
        active = repository.active_appointment_for_attempt(session, attempt.id)
        if active is not None and active.state == DefenceAppointmentState.CONFIRMED.value:
            raise _problem(
                409,
                ErrorCode.SCHEDULING_NO_TARGETS,
                "The enrolment attempt already has a confirmed appointment.",
            )
        if committee_repository.active_committee_for_attempt(session, attempt.id) is None:
            raise _problem(
                409,
                ErrorCode.COMMITTEE_MISSING,
                "The enrolment attempt has no active committee.",
            )
        if trigger is SchedulingRunTrigger.LATE_ENROLMENT:
            if (
                call.kind != DefenceCallKind.ORDINARY.value
                or attempt.enrolment_source != ThesisAttemptEnrolmentSource.LATE_ORDINARY.value
            ):
                raise _problem(
                    422,
                    ErrorCode.SCHEDULING_TRIGGER_INVALID,
                    "A late-enrolment run requires a late ordinary attempt.",
                )
        elif (
            call.kind != DefenceCallKind.ADDITIONAL.value
            or attempt.enrolment_source != ThesisAttemptEnrolmentSource.ADDITIONAL.value
        ):
            raise _problem(
                422,
                ErrorCode.SCHEDULING_TRIGGER_INVALID,
                "An additional-call run requires an additional-call attempt.",
            )
        return [attempt]

    def create_run(
        self,
        actor: Actor,
        call_id: str,
        payload: SchedulingRunCreate,
        context: RequestContext,
    ) -> SchedulingRunRead:
        self._require(actor, Permission.SCHEDULING_RUN)
        with self.database.write_session() as session:
            call = session.get(DefenceCall, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            term = session.get(Term, call.term_id)
            if term is None:
                raise _not_found("The term does not exist.")
            if repository.active_run_for_call(session, call.id) is not None:
                raise _problem(
                    409,
                    ErrorCode.SCHEDULING_RUN_IN_PROGRESS,
                    "A scheduling run is already pending or running for this call.",
                )
            self._validate_call_configuration(session, call)
            targets = self._select_targets(session, call, payload)
            now = utc_now()
            run = SchedulingRun(
                call_id=call.id,
                term_id=term.id,
                scope=payload.scope.value,
                trigger=payload.trigger.value,
                status=SchedulingRunStatus.PENDING.value,
                policy_version=SCHEDULING_POLICY_VERSION,
                parameters_json=json.dumps(
                    self._parameters(call),
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                targets_json=json.dumps(
                    [
                        {
                            "attempt_id": attempt.id,
                            "thesis_id": attempt.thesis_id,
                        }
                        for attempt in targets
                    ],
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                target_count=len(targets),
                requested_by_user_id=actor.user_id,
                available_at=now,
                attempts=0,
                max_attempts=SCHEDULING_MAX_ATTEMPTS,
            )
            session.add(run)
            try:
                session.flush()
            except IntegrityError as exc:
                raise _problem(
                    409,
                    ErrorCode.SCHEDULING_RUN_IN_PROGRESS,
                    "A scheduling run is already pending or running for this call.",
                ) from exc
            record_audit(
                session,
                action="scheduling.run.requested",
                entity_type="scheduling_run",
                entity_id=run.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "call_id": call.id,
                    "term_id": term.id,
                    "scope": run.scope,
                    "trigger": run.trigger,
                    "target_count": run.target_count,
                    "policy_version": run.policy_version,
                },
            )
            return self._run_read(session, run)

    def get_run(self, actor: Actor, run_id: str) -> SchedulingRunRead:
        self._require(actor, Permission.SCHEDULING_READ)
        with self.database.read_session() as session:
            run = repository.get_run(session, run_id)
            if run is None:
                raise _not_found("The scheduling run does not exist.")
            access = overview_access(actor)
            if access is None or not access.all_records:
                raise _forbidden("You cannot read this scheduling run.")
            return self._run_read(session, run)

    def list_appointments(
        self,
        actor: Actor,
        *,
        call_id: str,
        slot_date: date | None,
        appointment_state: DefenceAppointmentState | None,
        room_id: str | None,
        limit: int,
        offset: int,
    ) -> DefenceAppointmentList:
        self._require(actor, Permission.SCHEDULING_READ)
        with self.database.read_session() as session:
            call = session.get(DefenceCall, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            access = overview_access(actor)
            teacher_id: str | None = None
            student_id: str | None = None
            if access is not None and access.all_records:
                states = (
                    (appointment_state.value,)
                    if appointment_state is not None
                    else (
                        DefenceAppointmentState.PROVISIONAL.value,
                        DefenceAppointmentState.CONFIRMED.value,
                    )
                )
            else:
                teacher = session.scalar(
                    select(Teacher).where(Teacher.person_id == actor.user.person_id)
                )
                student = people_repository.get_student_by_person_id(
                    session,
                    actor.user.person_id,
                )
                if teacher is not None:
                    teacher_id = teacher.id
                elif student is not None:
                    student_id = student.id
                else:
                    raise _forbidden("You cannot read this defence schedule.")
                states = (DefenceAppointmentState.CONFIRMED.value,)

            rows, total = repository.list_appointments(
                session,
                call_id=call.id,
                states=states,
                slot_date=slot_date,
                room_id=room_id,
                teacher_id=teacher_id,
                student_id=student_id,
                limit=limit,
                offset=offset,
            )
            return DefenceAppointmentList(
                items=[self._appointment_read(session, row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def confirm_appointment(
        self,
        actor: Actor,
        appointment_id: str,
        payload: AppointmentConfirm,
        context: RequestContext,
    ) -> DefenceAppointmentRead:
        self._require(actor, Permission.SCHEDULING_CONFIRM)
        with self.database.write_session() as session:
            appointment = repository.get_appointment(session, appointment_id)
            if appointment is None:
                raise _not_found("The defence appointment does not exist.")
            if appointment.version != payload.version:
                raise _stale()
            if appointment.state != DefenceAppointmentState.PROVISIONAL.value:
                raise _problem(
                    409,
                    ErrorCode.APPOINTMENT_NOT_PROVISIONAL,
                    "Only a provisional appointment can be confirmed.",
                )
            call = session.get(DefenceCall, appointment.call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            self._guard_no_active_run(session, call.id)
            candidate = _booking_for(session, appointment)
            existing = _load_bookings(
                session,
                states=(DefenceAppointmentState.CONFIRMED.value,),
            )
            rules = _validate_candidates(
                session,
                call=call,
                candidates=[candidate],
                existing_bookings=existing,
                ignored_ids=set(),
            ).get(appointment.id, ())
            if rules:
                raise _appointment_rules_error(
                    ErrorCode.APPOINTMENT_STALE,
                    rules,
                    "The appointment no longer satisfies the scheduling constraints.",
                )
            now = utc_now()
            appointment.state = DefenceAppointmentState.CONFIRMED.value
            appointment.pinned = True
            appointment.confirmed_by_user_id = actor.user_id
            appointment.confirmed_at = now
            appointment.updated_at = now
            record_audit(
                session,
                action="defence.appointment.confirmed",
                entity_type="defence_appointment",
                entity_id=appointment.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "slot_id": appointment.slot_id,
                    "room_id": appointment.room_id,
                },
            )
            _notify_appointment(
                session,
                actor=actor,
                context=context,
                appointment=appointment,
                template=DEFENCE_APPOINTMENT_CONFIRMED_TEMPLATE,
            )
            session.flush()
            return self._appointment_read(session, appointment)

    def confirm_run(
        self,
        actor: Actor,
        run_id: str,
        payload: SchedulingRunConfirm,
        context: RequestContext,
    ) -> SchedulingRunRead:
        self._require(actor, Permission.SCHEDULING_CONFIRM)
        if not actor.is_superuser and Role.CLERK_ADMIN not in actor.roles:
            raise _forbidden("Only a clerk administrator can bulk-confirm a run.")
        with self.database.write_session() as session:
            run = repository.get_run(session, run_id)
            if run is None:
                raise _not_found("The scheduling run does not exist.")
            if run.version != payload.version:
                raise _stale()
            if run.status != SchedulingRunStatus.COMPLETED.value:
                raise _problem(
                    409,
                    ErrorCode.SCHEDULING_RUN_NOT_COMPLETED,
                    "Only a completed run can be confirmed.",
                )
            call = session.get(DefenceCall, run.call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            self._guard_no_active_run(session, call.id)
            appointments = [
                session.get(DefenceAppointment, appointment_id)
                for appointment_id in _plan_appointment_ids(run)
            ]
            candidates_rows = [
                appointment
                for appointment in appointments
                if appointment is not None
                and appointment.state == DefenceAppointmentState.PROVISIONAL.value
            ]
            if not candidates_rows:
                raise _problem(
                    409,
                    ErrorCode.APPOINTMENT_NOT_PROVISIONAL,
                    "The run has no provisional appointment left to confirm.",
                )
            candidates = [_booking_for(session, appointment) for appointment in candidates_rows]
            existing = _load_bookings(
                session,
                states=(DefenceAppointmentState.CONFIRMED.value,),
            )
            validation = _validate_candidates(
                session,
                call=call,
                candidates=candidates,
                existing_bookings=existing,
                ignored_ids=set(),
            )
            failures = [
                (appointment_id, rules) for appointment_id, rules in validation.items() if rules
            ]
            if failures:
                appointment_id, rules = failures[0]
                raise _appointment_rules_error(
                    ErrorCode.APPOINTMENT_STALE,
                    rules,
                    f"Appointment {appointment_id} no longer satisfies the schedule.",
                )
            now = utc_now()
            for appointment in candidates_rows:
                appointment.state = DefenceAppointmentState.CONFIRMED.value
                appointment.pinned = True
                appointment.confirmed_by_user_id = actor.user_id
                appointment.confirmed_at = now
                appointment.updated_at = now
                record_audit(
                    session,
                    action="defence.appointment.confirmed",
                    entity_type="defence_appointment",
                    entity_id=appointment.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={
                        "run_id": run.id,
                        "slot_id": appointment.slot_id,
                        "room_id": appointment.room_id,
                    },
                )
                _notify_appointment(
                    session,
                    actor=actor,
                    context=context,
                    appointment=appointment,
                    template=DEFENCE_APPOINTMENT_CONFIRMED_TEMPLATE,
                )
            session.flush()
            return self._run_read(session, run)

    def move_appointment(
        self,
        actor: Actor,
        appointment_id: str,
        payload: AppointmentMove,
        context: RequestContext,
    ) -> DefenceAppointmentRead:
        self._require(actor, Permission.SCHEDULING_MOVE)
        with self.database.write_session() as session:
            appointment = repository.get_appointment(session, appointment_id)
            if appointment is None:
                raise _not_found("The defence appointment does not exist.")
            if appointment.version != payload.version:
                raise _stale()
            if appointment.state != DefenceAppointmentState.PROVISIONAL.value:
                raise _problem(
                    409,
                    ErrorCode.APPOINTMENT_NOT_PROVISIONAL,
                    "Only a provisional appointment can be moved.",
                )
            call = session.get(DefenceCall, appointment.call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            self._guard_no_active_run(session, call.id)
            target_slot = session.get(DefenceSlot, payload.slot_id)
            if target_slot is None or target_slot.call_id != call.id:
                raise _problem(
                    422,
                    ErrorCode.VALIDATION_ERROR,
                    "The target slot does not belong to the defence call.",
                )
            old = _booking_for(session, appointment)
            existing = _load_bookings(
                session,
                states=(
                    DefenceAppointmentState.PROVISIONAL.value,
                    DefenceAppointmentState.CONFIRMED.value,
                ),
                exclude_ids={appointment.id},
            )
            room, _candidate = _room_candidates(
                session,
                call=call,
                old=old,
                target_slot=target_slot,
                existing_bookings=existing,
                target_state=DefenceAppointmentState.PROVISIONAL.value,
            )
            now = utc_now()
            appointment.state = DefenceAppointmentState.SUPERSEDED.value
            appointment.updated_at = now
            session.flush()
            successor = DefenceAppointment(
                attempt_id=appointment.attempt_id,
                committee_id=appointment.committee_id,
                call_id=appointment.call_id,
                slot_id=target_slot.id,
                room_id=room.id,
                run_id=None,
                state=DefenceAppointmentState.PROVISIONAL.value,
                source=DefenceAppointmentSource.MANUAL_MOVE.value,
                pinned=False,
                created_at=now,
                updated_at=now,
            )
            session.add(successor)
            session.flush()
            appointment.superseded_by_id = successor.id
            record_audit(
                session,
                action="defence.appointment.superseded",
                entity_type="defence_appointment",
                entity_id=appointment.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"superseded_by_id": successor.id},
            )
            record_audit(
                session,
                action="defence.appointment.created",
                entity_type="defence_appointment",
                entity_id=successor.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "slot_id": successor.slot_id,
                    "room_id": successor.room_id,
                    "source": successor.source,
                },
            )
            record_audit(
                session,
                action="defence.appointment.moved",
                entity_type="defence_appointment",
                entity_id=successor.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                reason=payload.reason,
                after={
                    "previous_appointment_id": appointment.id,
                    "previous_slot_id": old.slot_id,
                    "previous_room_id": old.room_id,
                    "slot_id": successor.slot_id,
                    "room_id": successor.room_id,
                },
            )
            session.flush()
            return self._appointment_read(session, successor)

    def reschedule_appointment(
        self,
        actor: Actor,
        appointment_id: str,
        payload: AppointmentReschedule,
        context: RequestContext,
    ) -> DefenceAppointmentRead:
        self._require(actor, Permission.SCHEDULING_RESCHEDULE)
        with self.database.write_session() as session:
            appointment = repository.get_appointment(session, appointment_id)
            if appointment is None:
                raise _not_found("The defence appointment does not exist.")
            if appointment.version != payload.version:
                raise _stale()
            if appointment.state != DefenceAppointmentState.CONFIRMED.value:
                raise _problem(
                    409,
                    ErrorCode.APPOINTMENT_NOT_CONFIRMED,
                    "Only a confirmed appointment can be rescheduled.",
                )
            reason = payload.reason.strip()
            if not reason:
                raise _problem(
                    422,
                    ErrorCode.VALIDATION_ERROR,
                    "A reschedule reason is required.",
                )
            call = session.get(DefenceCall, appointment.call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            self._guard_no_active_run(session, call.id)
            target_slot = session.get(DefenceSlot, payload.slot_id)
            if target_slot is None or target_slot.call_id != call.id:
                raise _problem(
                    422,
                    ErrorCode.VALIDATION_ERROR,
                    "The target slot does not belong to the defence call.",
                )
            old = _booking_for(session, appointment)
            existing = _load_bookings(
                session,
                states=(
                    DefenceAppointmentState.PROVISIONAL.value,
                    DefenceAppointmentState.CONFIRMED.value,
                ),
                exclude_ids={appointment.id},
            )
            room, _candidate = _room_candidates(
                session,
                call=call,
                old=old,
                target_slot=target_slot,
                existing_bookings=existing,
                target_state=DefenceAppointmentState.CONFIRMED.value,
            )
            now = utc_now()
            appointment.state = DefenceAppointmentState.SUPERSEDED.value
            appointment.updated_at = now
            session.flush()
            successor = DefenceAppointment(
                attempt_id=appointment.attempt_id,
                committee_id=appointment.committee_id,
                call_id=appointment.call_id,
                slot_id=target_slot.id,
                room_id=room.id,
                run_id=None,
                state=DefenceAppointmentState.CONFIRMED.value,
                source=DefenceAppointmentSource.MANUAL_RESCHEDULE.value,
                pinned=True,
                confirmed_by_user_id=actor.user_id,
                confirmed_at=now,
                created_at=now,
                updated_at=now,
            )
            session.add(successor)
            session.flush()
            appointment.superseded_by_id = successor.id
            record_audit(
                session,
                action="defence.appointment.superseded",
                entity_type="defence_appointment",
                entity_id=appointment.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"superseded_by_id": successor.id},
            )
            record_audit(
                session,
                action="defence.appointment.created",
                entity_type="defence_appointment",
                entity_id=successor.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "slot_id": successor.slot_id,
                    "room_id": successor.room_id,
                    "source": successor.source,
                },
            )
            record_audit(
                session,
                action="defence.appointment.rescheduled",
                entity_type="defence_appointment",
                entity_id=successor.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                reason=reason,
                after={
                    "previous_appointment_id": appointment.id,
                    "previous_slot_id": old.slot_id,
                    "previous_room_id": old.room_id,
                    "slot_id": successor.slot_id,
                    "room_id": successor.room_id,
                },
            )
            _notify_appointment(
                session,
                actor=actor,
                context=context,
                appointment=successor,
                template=DEFENCE_APPOINTMENT_RESCHEDULED_TEMPLATE,
                previous=old,
                reason=reason,
            )
            session.flush()
            return self._appointment_read(session, successor)

    def cancel_appointment(
        self,
        actor: Actor,
        appointment_id: str,
        payload: AppointmentCancel,
        context: RequestContext,
    ) -> DefenceAppointmentRead:
        with self.database.write_session() as session:
            appointment = repository.get_appointment(session, appointment_id)
            if appointment is None:
                raise _not_found("The defence appointment does not exist.")
            if appointment.version != payload.version:
                raise _stale()
            if appointment.state == DefenceAppointmentState.PROVISIONAL.value:
                self._require(actor, Permission.SCHEDULING_MOVE)
            elif appointment.state == DefenceAppointmentState.CONFIRMED.value:
                self._require(actor, Permission.SCHEDULING_RESCHEDULE)
            else:
                raise _problem(
                    409,
                    ErrorCode.APPOINTMENT_TERMINAL,
                    "The appointment is already terminal.",
                )
            reason = payload.reason.strip()
            if not reason:
                raise _problem(
                    422,
                    ErrorCode.VALIDATION_ERROR,
                    "A cancellation reason is required.",
                )
            call = session.get(DefenceCall, appointment.call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            self._guard_no_active_run(session, call.id)
            was_confirmed = appointment.state == DefenceAppointmentState.CONFIRMED.value
            previous = _booking_for(session, appointment)
            now = utc_now()
            appointment.state = DefenceAppointmentState.CANCELLED.value
            appointment.cancelled_by_user_id = actor.user_id
            appointment.cancelled_at = now
            appointment.cancel_reason = reason
            appointment.updated_at = now
            record_audit(
                session,
                action="defence.appointment.cancelled",
                entity_type="defence_appointment",
                entity_id=appointment.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                reason=reason,
                after={
                    "slot_id": appointment.slot_id,
                    "room_id": appointment.room_id,
                },
            )
            if was_confirmed:
                _notify_appointment(
                    session,
                    actor=actor,
                    context=context,
                    appointment=appointment,
                    template=DEFENCE_APPOINTMENT_CANCELLED_TEMPLATE,
                    previous=previous,
                    reason=reason,
                )
            session.flush()
            return self._appointment_read(session, appointment)

    def _appointment_read(
        self,
        session: Session,
        appointment: DefenceAppointment,
    ) -> DefenceAppointmentRead:
        attempt = session.get(ThesisAttempt, appointment.attempt_id)
        if attempt is None:
            raise _not_found("The enrolment attempt does not exist.")
        thesis = session.get(Thesis, attempt.thesis_id)
        if thesis is None:
            raise _not_found("The thesis does not exist.")
        slot = session.get(DefenceSlot, appointment.slot_id)
        if slot is None:
            raise _not_found("The defence slot does not exist.")
        room = session.get(Room, appointment.room_id)
        if room is None:
            raise _not_found("The defence room does not exist.")
        return DefenceAppointmentRead(
            id=appointment.id,
            attempt_id=appointment.attempt_id,
            thesis_id=attempt.thesis_id,
            student_id=attempt.student_id,
            committee_id=appointment.committee_id,
            call_id=appointment.call_id,
            slot_id=appointment.slot_id,
            slot_date=slot.slot_date,
            start_time=slot.start_time,
            end_time=slot.end_time,
            room_id=appointment.room_id,
            room_code=room.code,
            room_name=room.name,
            state=DefenceAppointmentState(appointment.state),
            source=DefenceAppointmentSource(appointment.source),
            pinned=appointment.pinned,
            run_id=appointment.run_id,
            confirmed_by_user_id=appointment.confirmed_by_user_id,
            confirmed_at=appointment.confirmed_at,
            cancelled_by_user_id=appointment.cancelled_by_user_id,
            cancelled_at=appointment.cancelled_at,
            cancel_reason=appointment.cancel_reason,
            superseded_by_id=appointment.superseded_by_id,
            version=appointment.version,
            created_at=appointment.created_at,
            updated_at=appointment.updated_at,
        )

    def _run_appointments(
        self,
        session: Session,
        run: SchedulingRun,
    ) -> list[DefenceAppointmentRead]:
        plan = _json_list(run.plan_snapshot_json)
        appointment_ids: list[str] = []
        for item in plan:
            if isinstance(item, dict):
                value = item.get("appointment_id")
                if isinstance(value, str):
                    appointment_ids.append(value)
        return [
            self._appointment_read(session, appointment)
            for appointment in repository.appointments_by_ids(session, appointment_ids)
        ]

    def _run_read(self, session: Session, run: SchedulingRun) -> SchedulingRunRead:
        diagnostics = [
            SchedulingDiagnosticRead.model_validate(item)
            for item in _json_list(run.diagnostics_json)
            if isinstance(item, dict)
        ]
        return SchedulingRunRead(
            id=run.id,
            call_id=run.call_id,
            term_id=run.term_id,
            scope=SchedulingRunScope(run.scope),
            trigger=SchedulingRunTrigger(run.trigger),
            status=SchedulingRunStatus(run.status),
            solver_status=(
                SchedulingSolverStatus(run.solver_status) if run.solver_status is not None else None
            ),
            policy_version=run.policy_version,
            parameters=_json_dict(run.parameters_json),
            target_count=run.target_count,
            assigned_count=run.assigned_count,
            created_count=run.created_count,
            changed_count=run.changed_count,
            diagnostic_count=run.diagnostic_count,
            diagnostics=diagnostics,
            appointments=self._run_appointments(session, run),
            requested_by_user_id=run.requested_by_user_id,
            error_code=run.error_code,
            error_message=run.error_message,
            started_at=run.started_at,
            completed_at=run.completed_at,
            version=run.version,
            created_at=run.created_at,
            updated_at=run.updated_at,
        )
