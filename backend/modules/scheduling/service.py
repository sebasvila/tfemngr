"""Scheduling run creation, run reads, and the call appointment schedule."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.committees import repository as committee_repository
from backend.modules.committees.models import CommitteeMember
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
    Term,
)
from backend.modules.reference.schemas import (
    DefenceCallList,
    DefenceCallRead,
    RoomList,
    RoomRead,
)
from backend.modules.scheduling import calendar, repository
from backend.modules.scheduling.constraints import (
    Booking as _Booking,
)
from backend.modules.scheduling.constraints import (
    appointment_rules_error as _appointment_rules_error,
)
from backend.modules.scheduling.constraints import (
    availability_factors as _availability_factors,
)
from backend.modules.scheduling.constraints import (
    booking_for as _booking_for,
)
from backend.modules.scheduling.constraints import (
    load_bookings as _load_bookings,
)
from backend.modules.scheduling.constraints import (
    room_candidates as _room_candidates,
)
from backend.modules.scheduling.constraints import (
    validate_candidates as _validate_candidates,
)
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
    AppointmentTargetSlotList,
    AppointmentTargetSlotRead,
    DefenceAppointmentList,
    DefenceAppointmentRead,
    MyDefenceAppointmentList,
    MyDefenceAppointmentRead,
    SchedulingConsoleRead,
    SchedulingDiagnosticRead,
    SchedulingRunConfirm,
    SchedulingRunCreate,
    SchedulingRunList,
    SchedulingRunRead,
    SchedulingRunSummaryRead,
)
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.platform.db import Database
from backend.platform.errors import ErrorCode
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
from backend.shared.time import as_utc, utc_now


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


def _defence_call_read(value: DefenceCall) -> DefenceCallRead:
    return DefenceCallRead(
        id=value.id,
        term_id=value.term_id,
        code=value.code,
        name=value.name,
        kind=DefenceCallKind(value.kind),
        submission_deadline=as_utc(value.submission_deadline),
        enrolment_opens_at=as_utc(value.enrolment_opens_at),
        enrolment_closes_at=as_utc(value.enrolment_closes_at),
        defence_starts_on=value.defence_starts_on,
        defence_ends_on=value.defence_ends_on,
        consecutive_service_limit=value.consecutive_service_limit,
        max_simultaneous_defences=value.max_simultaneous_defences,
        solver_time_limit_seconds=value.solver_time_limit_seconds,
        issue_cutoff_weeks=value.issue_cutoff_weeks,
        issue_cutoff_date=value.defence_starts_on - timedelta(weeks=value.issue_cutoff_weeks),
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _room_read(value: Room) -> RoomRead:
    return RoomRead(
        id=value.id,
        code=value.code,
        name=value.name,
        concurrent_defences=value.concurrent_defences,
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _plan_appointment_ids(run: SchedulingRun) -> list[str]:
    ids: list[str] = []
    for item in _json_list(run.plan_snapshot_json):
        if isinstance(item, dict):
            value = item.get("appointment_id")
            if isinstance(value, str):
                ids.append(value)
    return ids


def _past_slot_error(
    code: ErrorCode = ErrorCode.APPOINTMENT_CONSTRAINT_VIOLATED,
) -> Exception:
    return _appointment_rules_error(
        code,
        ("SLOT_PAST",),
        "The defence slot has already started.",
    )


class SchedulingService:
    """Application boundary for scheduling runs and appointment reads."""

    def __init__(
        self,
        database: Database,
        timezone: str = "Europe/Andorra",
        public_base_url: str = "http://localhost:8080",
    ) -> None:
        self.database = database
        self.timezone = timezone
        self.public_base_url = public_base_url.rstrip("/")

    def _now(self) -> datetime:
        return datetime.now(ZoneInfo(self.timezone))

    @staticmethod
    def _is_past_slot(
        slot_date: date,
        start_time: time,
        now: datetime,
    ) -> bool:
        return datetime.combine(slot_date, start_time, tzinfo=now.tzinfo) <= now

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
        self._require(actor, Permission.SCHEDULING_MANAGE_READ)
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
        can_manage = Permission.SCHEDULING_MANAGE_READ in actor.permissions
        if not can_manage and actor.roles & {Role.VICEDEAN, Role.DEGREE_COORDINATOR}:
            raise _forbidden("You cannot read this defence schedule.")
        with self.database.read_session() as session:
            call = session.get(DefenceCall, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            teacher_id: str | None = None
            student_id: str | None = None
            if can_manage:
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
                items=self._appointment_reads(session, rows),
                total=total,
                limit=limit,
                offset=offset,
            )

    def list_my_appointments(
        self,
        actor: Actor,
        *,
        limit: int,
        offset: int,
    ) -> MyDefenceAppointmentList:
        self._require(actor, Permission.SCHEDULING_READ)
        with self.database.read_session() as session:
            teacher = session.scalar(
                select(Teacher).where(Teacher.person_id == actor.user.person_id)
            )
            student = people_repository.get_student_by_person_id(
                session,
                actor.user.person_id,
            )
            if teacher is None and student is None:
                return MyDefenceAppointmentList(
                    items=[],
                    total=0,
                    limit=limit,
                    offset=offset,
                )

            ids: set[str] = set()
            if teacher is not None:
                ids.update(
                    session.scalars(
                        select(DefenceAppointment.id)
                        .join(
                            CommitteeMember,
                            CommitteeMember.committee_id == DefenceAppointment.committee_id,
                        )
                        .where(
                            CommitteeMember.teacher_id == teacher.id,
                            DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
                        )
                    ).all()
                )
                ids.update(
                    session.scalars(
                        select(DefenceAppointment.id)
                        .join(
                            ThesisAttempt,
                            ThesisAttempt.id == DefenceAppointment.attempt_id,
                        )
                        .join(
                            ThesisSupervisor,
                            ThesisSupervisor.thesis_id == ThesisAttempt.thesis_id,
                        )
                        .where(
                            ThesisSupervisor.teacher_id == teacher.id,
                            DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
                        )
                    ).all()
                )
            elif student is not None:
                ids.update(
                    session.scalars(
                        select(DefenceAppointment.id)
                        .join(
                            ThesisAttempt,
                            ThesisAttempt.id == DefenceAppointment.attempt_id,
                        )
                        .where(
                            ThesisAttempt.student_id == student.id,
                            DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
                        )
                    ).all()
                )

            rows = list(
                session.scalars(
                    select(DefenceAppointment)
                    .where(DefenceAppointment.id.in_(ids))
                    .order_by(DefenceAppointment.created_at, DefenceAppointment.id)
                ).all()
            )
            attempt_ids = {row.attempt_id for row in rows}
            attempts = {
                attempt.id: attempt
                for attempt in session.scalars(
                    select(ThesisAttempt).where(ThesisAttempt.id.in_(attempt_ids))
                ).all()
            }
            thesis_ids = {attempt.thesis_id for attempt in attempts.values()}
            theses = {
                thesis.id: thesis
                for thesis in session.scalars(select(Thesis).where(Thesis.id.in_(thesis_ids))).all()
            }
            student_ids = {attempt.student_id for attempt in attempts.values()}
            students = people_repository.students_by_ids(session, list(student_ids))
            call_ids = {row.call_id for row in rows}
            calls = {
                call.id: call
                for call in session.scalars(
                    select(DefenceCall).where(DefenceCall.id.in_(call_ids))
                ).all()
            }
            slot_ids = {row.slot_id for row in rows}
            slots = {
                slot.id: slot
                for slot in session.scalars(
                    select(DefenceSlot).where(DefenceSlot.id.in_(slot_ids))
                ).all()
            }
            room_ids = {row.room_id for row in rows}
            rooms = {
                room.id: room
                for room in session.scalars(select(Room).where(Room.id.in_(room_ids))).all()
            }

            rows.sort(
                key=lambda row: (
                    slots[row.slot_id].slot_date if row.slot_id in slots else date.min,
                    slots[row.slot_id].start_time if row.slot_id in slots else time.min,
                    row.id,
                )
            )
            role_contexts = (
                calendar.role_contexts(
                    session,
                    teacher_id=teacher.id,
                    rows=rows,
                    attempts=attempts,
                )
                if teacher is not None
                else {}
            )
            now_utc = self._now().astimezone(UTC)
            total = len(rows)
            page = rows[offset : offset + limit]
            items: list[MyDefenceAppointmentRead] = []
            for row in page:
                attempt = attempts.get(row.attempt_id)
                thesis = theses.get(attempt.thesis_id) if attempt else None
                student_row = students.get(attempt.student_id) if attempt else None
                call = calls.get(row.call_id)
                slot = slots.get(row.slot_id)
                room = rooms.get(row.room_id)
                if (
                    attempt is None
                    or thesis is None
                    or call is None
                    or slot is None
                    or room is None
                ):
                    continue
                role_context = role_contexts.get(row.id)
                _starts, ends_at = calendar.slot_interval_utc(slot, self.timezone)
                items.append(
                    MyDefenceAppointmentRead(
                        id=row.id,
                        attempt_id=attempt.id,
                        thesis_id=thesis.id,
                        thesis_title=thesis.title,
                        student_name=(
                            student_row.person.display_name if student_row is not None else ""
                        ),
                        call_id=call.id,
                        call_name=call.name,
                        slot_id=slot.id,
                        slot_date=slot.slot_date,
                        start_time=slot.start_time,
                        end_time=slot.end_time,
                        room_id=room.id,
                        room_code=room.code,
                        room_name=room.name,
                        committee_id=row.committee_id,
                        state=DefenceAppointmentState(row.state),
                        version=row.version,
                        role_kind=(role_context[0] if role_context is not None else None),
                        role=role_context[1] if role_context is not None else None,
                        is_past=ends_at <= now_utc,
                    )
                )
            return MyDefenceAppointmentList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    def list_my_agenda(
        self,
        actor: Actor,
        *,
        limit: int,
        offset: int,
    ) -> MyDefenceAppointmentList:
        self._require(actor, Permission.SCHEDULING_READ)
        with self.database.read_session() as session:
            teacher = session.scalar(
                select(Teacher).where(Teacher.person_id == actor.user.person_id)
            )
            if teacher is None:
                return MyDefenceAppointmentList(
                    items=[],
                    total=0,
                    limit=limit,
                    offset=offset,
                )
            entries = calendar.list_agenda_entries(
                session,
                teacher_id=teacher.id,
                now=self._now(),
                timezone=self.timezone,
            )
            total = len(entries)
            items = [
                MyDefenceAppointmentRead(
                    id=entry.appointment_id,
                    attempt_id=entry.attempt_id,
                    thesis_id=entry.thesis_id,
                    thesis_title=entry.thesis_title,
                    student_name=entry.student_name,
                    call_id=entry.call_id,
                    call_name=entry.call_name,
                    slot_id=entry.slot_id,
                    slot_date=entry.slot_date,
                    start_time=entry.start_time,
                    end_time=entry.end_time,
                    room_id=entry.room_id,
                    room_code=entry.room_code,
                    room_name=entry.room_name,
                    committee_id=entry.committee_id,
                    state=entry.state,
                    version=entry.version,
                    role_kind=entry.role_kind,
                    role=entry.role,
                    is_past=entry.is_past,
                )
                for entry in entries[offset : offset + limit]
            ]
            return MyDefenceAppointmentList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    def download_my_agenda_ics(
        self,
        actor: Actor,
        *,
        if_none_match: str | None = None,
    ) -> calendar.IcsDownload:
        self._require(actor, Permission.SCHEDULING_READ)
        with self.database.read_session() as session:
            teacher = session.scalar(
                select(Teacher).where(Teacher.person_id == actor.user.person_id)
            )
            content = calendar.build_calendar_ics(
                session,
                teacher_id=teacher.id if teacher is not None else None,
                now=self._now(),
                timezone=self.timezone,
                public_base_url=self.public_base_url,
                locale=actor.user.locale,
            )
        etag = calendar.etag_for_content(content)
        return calendar.IcsDownload(
            content=content,
            etag=etag,
            not_modified=calendar.etag_matches(if_none_match, etag),
        )

    @staticmethod
    def _run_summary_list(
        rows: list[SchedulingRun],
        *,
        total: int,
        limit: int,
        offset: int,
    ) -> SchedulingRunList:
        return SchedulingRunList(
            items=[
                SchedulingRunSummaryRead(
                    id=row.id,
                    call_id=row.call_id,
                    term_id=row.term_id,
                    scope=SchedulingRunScope(row.scope),
                    trigger=SchedulingRunTrigger(row.trigger),
                    status=SchedulingRunStatus(row.status),
                    solver_status=(
                        SchedulingSolverStatus(row.solver_status)
                        if row.solver_status is not None
                        else None
                    ),
                    policy_version=row.policy_version,
                    target_count=row.target_count,
                    assigned_count=row.assigned_count,
                    created_count=row.created_count,
                    changed_count=row.changed_count,
                    diagnostic_count=row.diagnostic_count,
                    requested_by_user_id=row.requested_by_user_id,
                    error_code=row.error_code,
                    error_message=row.error_message,
                    started_at=row.started_at,
                    completed_at=row.completed_at,
                    version=row.version,
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                )
                for row in rows
            ],
            total=total,
            limit=limit,
            offset=offset,
        )

    def list_runs(
        self,
        actor: Actor,
        *,
        call_id: str,
        status: SchedulingRunStatus | None,
        limit: int,
        offset: int,
    ) -> SchedulingRunList:
        self._require(actor, Permission.SCHEDULING_MANAGE_READ)
        access = overview_access(actor)
        if access is None or not access.all_records:
            raise _forbidden("You cannot read scheduling runs.")
        with self.database.read_session() as session:
            call = session.get(DefenceCall, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            rows, total = repository.list_runs_for_call(
                session,
                call_id=call.id,
                status=status.value if status is not None else None,
                limit=limit,
                offset=offset,
            )
            return self._run_summary_list(
                rows,
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_console(self, actor: Actor) -> SchedulingConsoleRead:
        self._require(actor, Permission.SCHEDULING_MANAGE_READ)
        access = overview_access(actor)
        if access is None or not access.all_records:
            raise _forbidden("You cannot read the scheduling console.")
        with self.database.read_session() as session:
            call_rows, call_total = reference_repository.list_defence_calls(
                session,
                term_id=None,
                search=None,
                status=None,
                limit=100,
                offset=0,
            )
            calls = DefenceCallList(
                items=[_defence_call_read(row) for row in call_rows],
                total=call_total,
                limit=100,
                offset=0,
            )
            room_rows, room_total = reference_repository.list_rooms(
                session,
                search=None,
                status=None,
                limit=100,
                offset=0,
            )
            rooms = RoomList(
                items=[_room_read(row) for row in room_rows],
                total=room_total,
                limit=100,
                offset=0,
            )
            ordinary_calls = sorted(
                (row for row in call_rows if row.kind == DefenceCallKind.ORDINARY.value),
                key=lambda row: row.defence_starts_on,
            )
            all_calls = sorted(call_rows, key=lambda row: row.defence_starts_on)
            default_call = (
                ordinary_calls[0] if ordinary_calls else (all_calls[0] if all_calls else None)
            )
            if default_call is None:
                return SchedulingConsoleRead(
                    calls=calls,
                    rooms=rooms,
                    default_call_id=None,
                    runs=SchedulingRunList(items=[], total=0, limit=50, offset=0),
                    appointments=DefenceAppointmentList(
                        items=[],
                        total=0,
                        limit=50,
                        offset=0,
                    ),
                )
            run_rows, run_total = repository.list_runs_for_call(
                session,
                call_id=default_call.id,
                status=None,
                limit=50,
                offset=0,
            )
            appointment_rows, appointment_total = repository.list_appointments(
                session,
                call_id=default_call.id,
                states=(
                    DefenceAppointmentState.PROVISIONAL.value,
                    DefenceAppointmentState.CONFIRMED.value,
                ),
                slot_date=None,
                room_id=None,
                teacher_id=None,
                student_id=None,
                limit=50,
                offset=0,
            )
            return SchedulingConsoleRead(
                calls=calls,
                rooms=rooms,
                default_call_id=default_call.id,
                runs=self._run_summary_list(
                    run_rows,
                    total=run_total,
                    limit=50,
                    offset=0,
                ),
                appointments=DefenceAppointmentList(
                    items=self._appointment_reads(session, appointment_rows),
                    total=appointment_total,
                    limit=50,
                    offset=0,
                ),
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
            if self._is_past_slot(
                candidate.slot_date,
                candidate.start_time,
                self._now(),
            ):
                raise _past_slot_error(ErrorCode.APPOINTMENT_STALE)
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
            calendar.record_defence_calendar_change(
                session,
                attempt_id=appointment.attempt_id,
                appointment_id=appointment.id,
                changed_at=now,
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
            current = self._now()
            if any(
                self._is_past_slot(
                    candidate.slot_date,
                    candidate.start_time,
                    current,
                )
                for candidate in candidates
            ):
                raise _past_slot_error(ErrorCode.APPOINTMENT_STALE)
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
                calendar.record_defence_calendar_change(
                    session,
                    attempt_id=appointment.attempt_id,
                    appointment_id=appointment.id,
                    changed_at=now,
                )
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

    def list_target_slots(
        self,
        actor: Actor,
        appointment_id: str,
        *,
        slot_date: date | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> AppointmentTargetSlotList:
        with self.database.read_session() as session:
            appointment = repository.get_appointment(session, appointment_id)
            if appointment is None:
                raise _not_found("The defence appointment does not exist.")
            if appointment.state == DefenceAppointmentState.PROVISIONAL.value:
                self._require(actor, Permission.SCHEDULING_MOVE)
            elif appointment.state == DefenceAppointmentState.CONFIRMED.value:
                self._require(actor, Permission.SCHEDULING_RESCHEDULE)
            else:
                raise _problem(
                    409,
                    ErrorCode.APPOINTMENT_TERMINAL,
                    "Only a provisional or confirmed appointment can be moved.",
                )
            call = session.get(DefenceCall, appointment.call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            self._guard_no_active_run(session, call.id)
            attempt = session.get(ThesisAttempt, appointment.attempt_id)
            if attempt is None or attempt.status not in SCHEDULABLE_ATTEMPT_STATUSES:
                return AppointmentTargetSlotList(items=[], total=0, limit=limit, offset=offset)
            committee = committee_repository.active_committee_for_attempt(
                session,
                attempt.id,
            )
            if committee is None:
                return AppointmentTargetSlotList(items=[], total=0, limit=limit, offset=offset)
            members = committee_repository.list_members(session, committee.id)
            member_ids = {member.teacher_id for member in members}
            member_roles = {member.role for member in members}
            if len(member_ids) != 3 or member_roles != {
                "PRESIDENT",
                "FIRST_VOCAL",
                "SECOND_VOCAL",
            }:
                return AppointmentTargetSlotList(items=[], total=0, limit=limit, offset=offset)
            teachers = {
                teacher.id: teacher
                for teacher in session.scalars(
                    select(Teacher).where(Teacher.id.in_(member_ids))
                ).all()
            }
            if any(
                teacher_id not in teachers
                or teachers[teacher_id].status != RecordStatus.ACTIVE.value
                for teacher_id in member_ids
            ):
                return AppointmentTargetSlotList(items=[], total=0, limit=limit, offset=offset)
            factors = _availability_factors(
                session,
                teacher_ids=member_ids,
                term_id=attempt.term_id,
                call_id=call.id,
            )
            if any(factor == 0 for factor in factors.values()):
                return AppointmentTargetSlotList(items=[], total=0, limit=limit, offset=offset)

            old = _booking_for(session, appointment)
            supervisor_ids = set(old.supervisor_teacher_ids)
            slots = repository.list_slots_for_call(session, call.id)
            if slot_date is not None:
                slots = [slot for slot in slots if slot.slot_date == slot_date]
            current = self._now()
            rooms = repository.list_active_rooms(session)
            blackouts = {
                (blackout.room_id, blackout.slot_id)
                for blackout in repository.list_blackouts_for_call(session, call.id)
            }
            existing = _load_bookings(
                session,
                states=(
                    DefenceAppointmentState.PROVISIONAL.value,
                    DefenceAppointmentState.CONFIRMED.value,
                ),
                exclude_ids={appointment.id},
            )
            room_slot_counts: dict[tuple[str, str], int] = {}
            call_slot_counts: dict[str, int] = {}
            teacher_slots: dict[str, set[str]] = {}
            for booking in existing:
                room_key = (booking.room_id, booking.slot_id)
                room_slot_counts[room_key] = room_slot_counts.get(room_key, 0) + 1
                call_slot_counts[booking.slot_id] = call_slot_counts.get(booking.slot_id, 0) + 1
                for teacher_id in (
                    *booking.committee_member_ids,
                    *booking.supervisor_teacher_ids,
                ):
                    teacher_slots.setdefault(teacher_id, set()).add(booking.slot_id)

            conflicting_teacher_ids = member_ids | supervisor_ids
            candidates: list[AppointmentTargetSlotRead] = []
            for slot in slots:
                if slot.id == appointment.slot_id:
                    continue
                if self._is_past_slot(slot.slot_date, slot.start_time, current):
                    continue
                if (
                    call.max_simultaneous_defences is not None
                    and call_slot_counts.get(slot.id, 0) >= call.max_simultaneous_defences
                ):
                    continue
                if any(
                    slot.id in teacher_slots.get(teacher_id, set())
                    for teacher_id in conflicting_teacher_ids
                ):
                    continue
                if not any(
                    (room.id, slot.id) not in blackouts
                    and room_slot_counts.get((room.id, slot.id), 0) < room.concurrent_defences
                    for room in rooms
                ):
                    continue
                candidates.append(
                    AppointmentTargetSlotRead(
                        id=slot.id,
                        call_id=slot.call_id,
                        slot_date=slot.slot_date,
                        start_time=slot.start_time,
                        end_time=slot.end_time,
                    )
                )
            total = len(candidates)
            page = candidates[offset : offset + limit]
            return AppointmentTargetSlotList(
                items=page,
                total=total,
                limit=limit,
                offset=offset,
            )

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
            if self._is_past_slot(
                target_slot.slot_date,
                target_slot.start_time,
                self._now(),
            ):
                raise _past_slot_error()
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
            if self._is_past_slot(
                target_slot.slot_date,
                target_slot.start_time,
                self._now(),
            ):
                raise _past_slot_error()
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
            calendar.record_defence_calendar_change(
                session,
                attempt_id=appointment.attempt_id,
                appointment_id=successor.id,
                changed_at=now,
            )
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
            if was_confirmed:
                calendar.record_defence_calendar_change(
                    session,
                    attempt_id=appointment.attempt_id,
                    appointment_id=appointment.id,
                    changed_at=now,
                )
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
        return self._appointment_reads(session, [appointment])[0]

    def _appointment_reads(
        self,
        session: Session,
        appointments: list[DefenceAppointment],
    ) -> list[DefenceAppointmentRead]:
        if not appointments:
            return []
        attempt_ids = {row.attempt_id for row in appointments}
        attempts = {
            row.id: row
            for row in session.scalars(
                select(ThesisAttempt).where(ThesisAttempt.id.in_(attempt_ids))
            ).all()
        }
        thesis_ids = {row.thesis_id for row in attempts.values()}
        theses = (
            {
                row.id: row
                for row in session.scalars(select(Thesis).where(Thesis.id.in_(thesis_ids))).all()
            }
            if thesis_ids
            else {}
        )
        student_ids = {row.student_id for row in attempts.values()}
        students = people_repository.students_by_ids(session, list(student_ids))
        slot_ids = {row.slot_id for row in appointments}
        slots = {
            row.id: row
            for row in session.scalars(
                select(DefenceSlot).where(DefenceSlot.id.in_(slot_ids))
            ).all()
        }
        room_ids = {row.room_id for row in appointments}
        rooms = {
            row.id: row for row in session.scalars(select(Room).where(Room.id.in_(room_ids))).all()
        }
        items: list[DefenceAppointmentRead] = []
        for appointment in appointments:
            attempt = attempts.get(appointment.attempt_id)
            if attempt is None:
                raise _not_found("The enrolment attempt does not exist.")
            thesis = theses.get(attempt.thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            slot = slots.get(appointment.slot_id)
            if slot is None:
                raise _not_found("The defence slot does not exist.")
            room = rooms.get(appointment.room_id)
            if room is None:
                raise _not_found("The defence room does not exist.")
            student = students.get(attempt.student_id)
            items.append(
                DefenceAppointmentRead(
                    id=appointment.id,
                    attempt_id=appointment.attempt_id,
                    thesis_id=attempt.thesis_id,
                    thesis_title=thesis.title,
                    student_id=attempt.student_id,
                    student_name=(student.person.display_name if student is not None else ""),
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
            )
        return items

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
        return self._appointment_reads(
            session,
            repository.appointments_by_ids(session, appointment_ids),
        )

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
