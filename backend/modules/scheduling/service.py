"""Scheduling run creation, run reads, and the call appointment schedule."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.committees import repository as committee_repository
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.overview import overview_access
from backend.modules.identity.roles import Permission
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Teacher
from backend.modules.reference import repository as reference_repository
from backend.modules.reference.models import DefenceCall, DefenceSlot, Room, Term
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
    DefenceAppointmentList,
    DefenceAppointmentRead,
    SchedulingDiagnosticRead,
    SchedulingRunCreate,
    SchedulingRunRead,
)
from backend.modules.theses.models import Thesis
from backend.platform.db import Database
from backend.platform.errors import ErrorCode
from backend.platform.problems import forbidden as _forbidden
from backend.platform.problems import not_found as _not_found
from backend.platform.problems import problem as _problem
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


class SchedulingService:
    """Application boundary for scheduling runs and appointment reads."""

    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def _require(actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _forbidden()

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
