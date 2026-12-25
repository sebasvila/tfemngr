"""Committee read services and the interim service projection."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.committees import repository
from backend.modules.committees.models import (
    Committee,
    CommitteeIssue,
    CommitteeMember,
    CommitteeReplacement,
    CommitteeRun,
)
from backend.modules.committees.planner import (
    CandidateTriple,
    CommitteePlanDiagnostic,
    CommitteePlanner,
    CommitteePlanRequest,
    CommitteePlanResult,
    CommitteeTarget,
    DeterministicBacktrackingPlanner,
    PlannedMember,
    PlannerTeacher,
    generate_candidates,
    member_rule_violations,
    plan_member,
)
from backend.modules.committees.policy import (
    COMMITTEE_FAIRNESS_WINDOW_YEARS,
    COMMITTEE_POLICY_VERSION,
    COMMITTEE_ROLES,
)
from backend.modules.committees.replacement import (
    ReplacementSelection,
    fixed_replacement_candidates,
    select_fixed_replacement,
    select_movable_replacement,
    single_member_candidates,
)
from backend.modules.committees.schemas import (
    CommitteeCallList,
    CommitteeCallRead,
    CommitteeConsoleRead,
    CommitteeDiagnosticRead,
    CommitteeIssueCreate,
    CommitteeIssueDecision,
    CommitteeIssueDecisionRead,
    CommitteeIssueDismiss,
    CommitteeIssueList,
    CommitteeIssueRead,
    CommitteeIssueSummaryRead,
    CommitteeMemberRead,
    CommitteeMemberSummaryRead,
    CommitteeRead,
    CommitteeReplacementCandidateList,
    CommitteeReplacementCandidateRead,
    CommitteeReplacementCreate,
    CommitteeReplacementList,
    CommitteeReplacementRead,
    CommitteeReplacementReject,
    CommitteeReplacementRetry,
    CommitteeReplacementSummaryRead,
    CommitteeRunCreate,
    CommitteeRunList,
    CommitteeRunRead,
    CommitteeRunSummaryRead,
    CommitteeSummaryList,
    CommitteeSummaryRead,
    MyCommitteeAppointmentRead,
    MyCommitteeIssueRead,
    MyCommitteeList,
    MyCommitteeOtherMemberRead,
    MyCommitteeRead,
    MyCommitteeReplacementRead,
)
from backend.modules.dossier.hooks import (
    sync_committee_activation_dossier,
    sync_replacement_dossier_grants,
)
from backend.modules.enrolment.models import ACTIVE_ATTEMPT_STATUSES, ThesisAttempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.overview import overview_access
from backend.modules.identity.roles import Permission, Role
from backend.modules.notifications.templates import (
    COMMITTEE_ISSUE_DISMISSED_TEMPLATE,
    COMMITTEE_ISSUE_REPLACEMENT_FAILED_TEMPLATE,
    DEFENCE_COMMITTEE_REPLACEMENT_TEMPLATE,
    DEFENCE_COMMITTEE_REPLACEMENT_UNSCHEDULED_TEMPLATE,
)
from backend.modules.notifications.workflow import notify, recipient_for_teacher
from backend.modules.people import repository as people_repository
from backend.modules.people.models import (
    Person,
    Student,
    Teacher,
    TeacherAvailabilityExclusion,
)
from backend.modules.reference import repository as reference_repository
from backend.modules.reference.models import DefenceCall, DefenceSlot, Degree, Room, Term
from backend.modules.registrar.models import RegistrarTask, RegistrarTaskItem
from backend.modules.registrar.service import (
    create_task_item_in_transaction,
    update_task_item_status,
)
from backend.modules.scheduling import calendar as scheduling_calendar
from backend.modules.scheduling import repository as scheduling_repository
from backend.modules.scheduling.constraints import (
    appointment_rules_error,
    booking_for,
    load_bookings,
    validate_candidates,
)
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.theses.models import Thesis, ThesisDegree, ThesisSupervisor
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.platform.problems import forbidden as _forbidden
from backend.platform.problems import not_found as _not_found
from backend.platform.problems import problem as _problem
from backend.platform.problems import stale as _stale
from backend.platform.problems import validation as _validation
from backend.shared.domain import (
    CommitteeIssueStatus,
    CommitteeMemberRole,
    CommitteeReplacementMode,
    CommitteeReplacementScope,
    CommitteeReplacementStatus,
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    CommitteeStatus,
    DefenceAppointmentSource,
    DefenceAppointmentState,
    DefenceCallKind,
    DegreeKind,
    RecordStatus,
    RegistrarTaskItemStatus,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisAttemptEnrolmentSource,
    ThesisDegreeKind,
    ThesisModality,
)
from backend.shared.time import utc_now


@dataclass(frozen=True)
class TeacherServiceSnapshot:
    """The interim committee service measure for one teacher."""

    teacher_id: str
    service_count: int
    capacity_units: Decimal
    weighted_load: Decimal | None
    last_served_at: datetime | None
    committee_ids: tuple[str, ...]


@dataclass(frozen=True)
class _PlannerContext:
    """Frozen teacher inputs shared by every target in one run."""

    teachers: tuple[PlannerTeacher, ...]
    by_id: dict[str, PlannerTeacher]
    service: dict[str, TeacherServiceSnapshot]
    exclusions: tuple[TeacherAvailabilityExclusion, ...]
    call_factors: dict[str, Decimal]


_LOAD_QUANTUM = Decimal("0.000001")


def _active_appointment(
    session: Session,
    attempt_id: str,
) -> DefenceAppointment | None:
    return session.scalar(
        select(DefenceAppointment)
        .where(
            DefenceAppointment.attempt_id == attempt_id,
            DefenceAppointment.state.in_(
                (
                    DefenceAppointmentState.PROVISIONAL.value,
                    DefenceAppointmentState.CONFIRMED.value,
                )
            ),
        )
        .limit(1)
    )


def _require_no_active_appointment(session: Session, attempt_id: str) -> None:
    if _active_appointment(session, attempt_id) is not None:
        raise _problem(
            409,
            ErrorCode.COMMITTEE_REPLACEMENT_REQUIRES_POST_SCHEDULING,
            "An active appointment requires the post-scheduling replacement path.",
        )


def _issue_cutoff_date(call: DefenceCall) -> date:
    return call.defence_starts_on - timedelta(weeks=call.issue_cutoff_weeks)


def _issue_cutoff_instant(call: DefenceCall, timezone: str) -> datetime:
    return datetime.combine(
        _issue_cutoff_date(call),
        time.min,
        tzinfo=ZoneInfo(timezone),
    ).astimezone(UTC)


def _notify_committee_replacement(
    session: Session,
    *,
    actor: Actor,
    context: RequestContext,
    replacement: CommitteeReplacement,
    appointment: DefenceAppointment | None,
    old_members: list[CommitteeMember],
    new_members: tuple[PlannedMember, ...],
) -> None:
    if appointment is not None and appointment.state != DefenceAppointmentState.CONFIRMED.value:
        return
    committee = repository.get_committee(session, replacement.old_committee_id)
    if committee is None:
        return
    attempt = repository.get_attempt(session, committee.attempt_id)
    if attempt is None:
        return
    thesis = session.get(Thesis, attempt.thesis_id)
    call = session.get(DefenceCall, committee.call_id)
    if thesis is None or call is None:
        return

    new_teacher_ids = {member.teacher_id for member in new_members}
    changed_roles = sorted(
        member.role for member in old_members if member.teacher_id not in new_teacher_ids
    )
    template = (
        DEFENCE_COMMITTEE_REPLACEMENT_TEMPLATE
        if appointment is not None
        else DEFENCE_COMMITTEE_REPLACEMENT_UNSCHEDULED_TEMPLATE
    )
    variables: dict[str, str] = {
        "thesis_title": thesis.title,
        "call_name": call.name,
        "changed_roles": ", ".join(changed_roles),
        "reason": replacement.reason,
    }
    if appointment is not None:
        slot = session.get(DefenceSlot, appointment.slot_id)
        room = session.get(Room, appointment.room_id)
        if slot is None or room is None:
            return
        variables.update(
            {
                "defence_date": slot.slot_date.isoformat(),
                "start_time": slot.start_time.strftime("%H:%M"),
                "end_time": slot.end_time.strftime("%H:%M"),
                "room_name": room.name,
            }
        )

    recipients: dict[str, Any] = {}

    def add(teacher_id: str) -> None:
        recipient = recipient_for_teacher(session, teacher_id)
        if recipient is not None:
            recipients.setdefault(recipient.person_id, recipient)

    for member in old_members:
        add(member.teacher_id)
    for new_member in new_members:
        add(new_member.teacher_id)
    for supervisor in session.scalars(
        select(ThesisSupervisor).where(
            ThesisSupervisor.thesis_id == attempt.thesis_id,
            ThesisSupervisor.teacher_id.is_not(None),
        )
    ).all():
        if supervisor.teacher_id is not None:
            add(supervisor.teacher_id)

    for person_id, recipient in recipients.items():
        notify(
            session,
            recipient=recipient,
            template=template,
            variables=variables,
            dedupe_key=f"{template.key}:{replacement.id}:{person_id}",
            aggregate_type="committee_replacement",
            aggregate_id=replacement.id,
            request_id=context.request_id,
            exclude_person_id=actor.user.person_id,
        )


def _issue_thesis(session: Session, issue: CommitteeIssue) -> Thesis | None:
    committee = repository.get_committee(session, issue.committee_id)
    if committee is None:
        return None
    attempt = repository.get_attempt(session, committee.attempt_id)
    if attempt is None:
        return None
    return session.get(Thesis, attempt.thesis_id)


def _notify_issue_dismissed(
    session: Session,
    *,
    actor: Actor,
    context: RequestContext,
    issue: CommitteeIssue,
    replacement_failed: bool,
    reason: str | None,
) -> None:
    recipient = recipient_for_teacher(session, issue.teacher_id)
    if recipient is None:
        return
    thesis = _issue_thesis(session, issue)
    template = (
        COMMITTEE_ISSUE_REPLACEMENT_FAILED_TEMPLATE
        if replacement_failed
        else COMMITTEE_ISSUE_DISMISSED_TEMPLATE
    )
    variables: dict[str, Any] = {
        "thesis_title": thesis.title if thesis is not None else "",
    }
    if not replacement_failed:
        if reason:
            variables["reason"] = reason
        else:
            variables["reason"] = (
                "No s'ha indicat cap motiu."
                if recipient.locale.value == "ca"
                else "No reason was provided."
            )
    notify(
        session,
        recipient=recipient,
        template=template,
        variables=variables,
        dedupe_key=f"{template.key}:{issue.id}:{recipient.person_id}",
        aggregate_type="committee_issue",
        aggregate_id=issue.id,
        request_id=context.request_id,
        exclude_person_id=actor.user.person_id,
    )


def _json_list(value: str) -> list[str]:
    parsed = json.loads(value)
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


def _json_dict(value: str) -> dict[str, Any]:
    parsed = json.loads(value)
    return parsed if isinstance(parsed, dict) else {}


def _teacher_name(session: Session, teacher_id: str | None) -> str | None:
    if teacher_id is None:
        return None
    teacher = session.get(Teacher, teacher_id)
    if teacher is None:
        return None
    person = session.get(Person, teacher.person_id)
    return person.display_name if person is not None else None


def _issue_read(value: CommitteeIssue) -> CommitteeIssueRead:
    return CommitteeIssueRead(
        id=value.id,
        committee_id=value.committee_id,
        committee_member_id=value.committee_member_id,
        teacher_id=value.teacher_id,
        created_by_user_id=value.created_by_user_id,
        decided_by_user_id=value.decided_by_user_id,
        decided_at=value.decided_at,
        decision_reason=value.decision_reason,
        reason=value.reason,
        status=CommitteeIssueStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _member_read(value: CommitteeMember, display_name: str) -> CommitteeMemberRead:
    return CommitteeMemberRead(
        id=value.id,
        committee_id=value.committee_id,
        teacher_id=value.teacher_id,
        display_name=display_name,
        role=CommitteeMemberRole(value.role),
        full_time_snapshot=value.full_time_snapshot,
        area_ids=_json_list(value.area_ids_snapshot),
        degree_ids=_json_list(value.degree_ids_snapshot),
        service_count=value.service_count_snapshot,
        weighted_load=value.weighted_load_snapshot,
        rule_trace=_json_dict(value.rule_trace_json),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


class CommitteeService:
    """Read committee runs and committees and build the service projection."""

    def __init__(
        self,
        database: Database,
        planner: CommitteePlanner | None = None,
        timezone: str = "Europe/Andorra",
    ) -> None:
        self.database = database
        self.planner = planner or DeterministicBacktrackingPlanner()
        self.timezone = timezone

    def _require(self, actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _forbidden()

    def _thesis_for_attempt(self, session: Session, attempt: ThesisAttempt) -> Thesis:
        thesis = session.get(Thesis, attempt.thesis_id)
        if thesis is None:
            raise _not_found("The thesis does not exist.")
        return thesis

    def _can_read_committee(
        self,
        actor: Actor,
        session: Session,
        committee: Committee,
        attempt: ThesisAttempt,
        thesis: Thesis,
    ) -> bool:
        access = overview_access(actor)
        if access is not None and access.all_records:
            return True
        if access is not None and thesis.degree_id in access.degree_ids:
            return True
        teacher = session.scalar(select(Teacher).where(Teacher.person_id == actor.user.person_id))
        if teacher is not None and repository.committee_member_for_teacher(
            session,
            committee_id=committee.id,
            teacher_id=teacher.id,
        ):
            return True
        student = people_repository.get_student_by_person_id(
            session,
            actor.user.person_id,
        )
        return student is not None and thesis.student_id == student.id

    def _teacher_display_names(
        self,
        session: Session,
        teacher_ids: set[str],
    ) -> dict[str, str]:
        if not teacher_ids:
            return {}
        teachers = session.scalars(select(Teacher).where(Teacher.id.in_(teacher_ids))).all()
        return {teacher.id: teacher.person.display_name for teacher in teachers}

    def _committee_read(
        self,
        session: Session,
        committee: Committee,
        display_names: dict[str, str] | None = None,
        members: list[CommitteeMember] | None = None,
    ) -> CommitteeRead:
        attempt = repository.get_attempt(session, committee.attempt_id)
        if attempt is None:
            raise _not_found("The enrolment attempt does not exist.")
        thesis = self._thesis_for_attempt(session, attempt)
        member_rows = (
            members if members is not None else repository.list_members(session, committee.id)
        )
        if display_names is None:
            display_names = self._teacher_display_names(
                session,
                {member.teacher_id for member in member_rows},
            )
        return CommitteeRead(
            id=committee.id,
            run_id=committee.run_id,
            attempt_id=committee.attempt_id,
            thesis_id=thesis.id,
            term_id=committee.term_id,
            call_id=committee.call_id,
            status=CommitteeStatus(committee.status),
            policy_version=committee.policy_version,
            reused_from_committee_id=committee.reused_from_committee_id,
            superseded_by_id=committee.superseded_by_id,
            members=[
                _member_read(
                    member,
                    display_names.get(member.teacher_id, member.teacher_id),
                )
                for member in member_rows
            ],
            version=committee.version,
            created_at=committee.created_at,
            updated_at=committee.updated_at,
        )

    def _run_read(
        self,
        session: Session,
        run: CommitteeRun,
        *,
        visible_thesis_ids: set[str] | None = None,
    ) -> CommitteeRunRead:
        all_committees = repository.list_committees_for_run(session, run.id)
        all_diagnostics = [
            CommitteeDiagnosticRead.model_validate(item)
            for item in json.loads(run.diagnostics_json)
        ]
        if visible_thesis_ids is None:
            output_committees = all_committees
            output_diagnostics = all_diagnostics
        else:
            attempt_ids = {committee.attempt_id for committee in all_committees}
            attempts = {
                attempt.id: attempt
                for attempt in session.scalars(
                    select(ThesisAttempt).where(ThesisAttempt.id.in_(attempt_ids))
                ).all()
            }
            output_committees = [
                committee
                for committee in all_committees
                if (
                    (attempt := attempts.get(committee.attempt_id)) is not None
                    and attempt.thesis_id in visible_thesis_ids
                )
            ]
            output_diagnostics = [
                diagnostic
                for diagnostic in all_diagnostics
                if diagnostic.thesis_id is None or diagnostic.thesis_id in visible_thesis_ids
            ]
        member_rows = {
            committee.id: repository.list_members(session, committee.id)
            for committee in output_committees
        }
        display_names = self._teacher_display_names(
            session,
            {member.teacher_id for members in member_rows.values() for member in members},
        )
        assigned_count = len(all_committees)
        reused_count = sum(
            1 for committee in all_committees if committee.reused_from_committee_id is not None
        )
        return CommitteeRunRead(
            id=run.id,
            call_id=run.call_id,
            term_id=run.term_id,
            scope=CommitteeRunScope(run.scope),
            trigger=CommitteeRunTrigger(run.trigger),
            status=CommitteeRunStatus(run.status),
            policy_version=run.policy_version,
            parameters=_json_dict(run.parameters_json),
            target_count=assigned_count + len(all_diagnostics),
            assigned_count=assigned_count,
            reused_count=reused_count,
            diagnostic_count=len(all_diagnostics),
            diagnostics=output_diagnostics,
            committees=[
                self._committee_read(
                    session,
                    committee,
                    display_names,
                    member_rows.get(committee.id),
                )
                for committee in output_committees
            ],
            scope_limited=visible_thesis_ids is not None,
            requested_by_user_id=run.requested_by_user_id,
            started_at=run.started_at,
            completed_at=run.completed_at,
            version=run.version,
            created_at=run.created_at,
            updated_at=run.updated_at,
        )

    def get_run(self, actor: Actor, run_id: str) -> CommitteeRunRead:
        self._require(actor, Permission.COMMITTEE_MANAGE_READ)
        with self.database.read_session() as session:
            run = repository.get_run(session, run_id)
            if run is None:
                raise _not_found("The committee run does not exist.")
            access = overview_access(actor)
            if access is None:
                raise _forbidden("You cannot read this committee run.")
            if access.all_records:
                return self._run_read(session, run)
            committees = repository.list_committees_for_run(session, run.id)
            attempts = {
                attempt.id: attempt
                for attempt in session.scalars(
                    select(ThesisAttempt).where(
                        ThesisAttempt.id.in_({committee.attempt_id for committee in committees})
                    )
                ).all()
            }
            thesis_ids = {attempt.thesis_id for attempt in attempts.values()}
            for item in json.loads(run.diagnostics_json):
                if item.get("thesis_id"):
                    thesis_ids.add(item["thesis_id"])
            theses = {
                thesis.id: thesis
                for thesis in session.scalars(select(Thesis).where(Thesis.id.in_(thesis_ids))).all()
            }
            visible_thesis_ids = {
                thesis.id for thesis in theses.values() if thesis.degree_id in access.degree_ids
            }
            return self._run_read(
                session,
                run,
                visible_thesis_ids=visible_thesis_ids,
            )

    def get_committee(self, actor: Actor, committee_id: str) -> CommitteeRead:
        self._require(actor, Permission.COMMITTEE_READ)
        if Permission.COMMITTEE_MANAGE_READ not in actor.permissions and actor.roles & {
            Role.VICEDEAN,
            Role.DEGREE_COORDINATOR,
        }:
            raise _forbidden("You cannot read committee management records.")
        with self.database.read_session() as session:
            committee = repository.get_committee(session, committee_id)
            if committee is None:
                raise _not_found("The committee does not exist.")
            attempt = repository.get_attempt(session, committee.attempt_id)
            if attempt is None:
                raise _not_found("The enrolment attempt does not exist.")
            thesis = self._thesis_for_attempt(session, attempt)
            if not self._can_read_committee(actor, session, committee, attempt, thesis):
                raise _forbidden("You cannot read this committee.")
            return self._committee_read(session, committee)

    def list_committee_calls(self, actor: Actor) -> CommitteeCallList:
        self._require(actor, Permission.COMMITTEE_MANAGE_READ)
        if overview_access(actor) is None:
            raise _forbidden("You cannot read committee calls.")
        with self.database.read_session() as session:
            calls = list(
                session.scalars(
                    select(DefenceCall)
                    .where(DefenceCall.status == RecordStatus.ACTIVE.value)
                    .order_by(
                        DefenceCall.enrolment_opens_at.desc(),
                        DefenceCall.code,
                        DefenceCall.id,
                    )
                    .limit(100)
                ).all()
            )
            return self._committee_call_list(calls)

    @staticmethod
    def _committee_call_list(calls: list[DefenceCall]) -> CommitteeCallList:
        return CommitteeCallList(
            items=[
                CommitteeCallRead(
                    id=call.id,
                    code=call.code,
                    name=call.name,
                    term_id=call.term_id,
                    status=call.status,
                )
                for call in calls
            ]
        )

    def get_console(self, actor: Actor) -> CommitteeConsoleRead:
        calls = self.list_committee_calls(actor)
        default_call_id = calls.items[0].id if calls.items else None
        if default_call_id is None:
            return CommitteeConsoleRead(
                calls=calls,
                default_call_id=None,
                runs=CommitteeRunList(items=[], total=0, limit=25, offset=0),
                committees=CommitteeSummaryList(items=[], total=0, limit=50, offset=0),
            )
        runs = self.list_runs_for_call(
            actor,
            default_call_id,
            status=None,
            limit=25,
            offset=0,
        )
        committees = self.list_committees_for_call(
            actor,
            default_call_id,
            status=None,
            limit=50,
            offset=0,
        )
        return CommitteeConsoleRead(
            calls=calls,
            default_call_id=default_call_id,
            runs=runs,
            committees=committees,
        )

    def list_runs_for_call(
        self,
        actor: Actor,
        call_id: str,
        *,
        status: CommitteeRunStatus | None,
        limit: int,
        offset: int,
    ) -> CommitteeRunList:
        self._require(actor, Permission.COMMITTEE_MANAGE_READ)
        if overview_access(actor) is None:
            raise _forbidden("You cannot read committee runs.")
        with self.database.read_session() as session:
            if session.get(DefenceCall, call_id) is None:
                raise _not_found("The defence call does not exist.")
            rows, total = repository.list_runs_for_call(
                session,
                call_id,
                status=status.value if status is not None else None,
                limit=limit,
                offset=offset,
            )
            run_ids = {run.id for run in rows}
            committee_rows = (
                session.execute(
                    select(Committee.run_id, Committee.reused_from_committee_id).where(
                        Committee.run_id.in_(run_ids)
                    )
                ).all()
                if run_ids
                else []
            )
            assigned: dict[str, int] = {}
            reused: dict[str, int] = {}
            for run_id, reused_from in committee_rows:
                assigned[run_id] = assigned.get(run_id, 0) + 1
                if reused_from is not None:
                    reused[run_id] = reused.get(run_id, 0) + 1
            items = []
            for run in rows:
                diagnostic_count = len(json.loads(run.diagnostics_json))
                assigned_count = assigned.get(run.id, 0)
                items.append(
                    CommitteeRunSummaryRead(
                        id=run.id,
                        call_id=run.call_id,
                        term_id=run.term_id,
                        scope=CommitteeRunScope(run.scope),
                        trigger=CommitteeRunTrigger(run.trigger),
                        status=CommitteeRunStatus(run.status),
                        policy_version=run.policy_version,
                        target_count=assigned_count + diagnostic_count,
                        assigned_count=assigned_count,
                        reused_count=reused.get(run.id, 0),
                        diagnostic_count=diagnostic_count,
                        requested_by_user_id=run.requested_by_user_id,
                        started_at=run.started_at,
                        completed_at=run.completed_at,
                        version=run.version,
                        created_at=run.created_at,
                        updated_at=run.updated_at,
                    )
                )
            return CommitteeRunList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    def list_committees_for_call(
        self,
        actor: Actor,
        call_id: str,
        *,
        status: CommitteeStatus | None,
        limit: int,
        offset: int,
    ) -> CommitteeSummaryList:
        self._require(actor, Permission.COMMITTEE_MANAGE_READ)
        access = overview_access(actor)
        if access is None:
            raise _forbidden("You cannot read committees.")
        with self.database.read_session() as session:
            if session.get(DefenceCall, call_id) is None:
                raise _not_found("The defence call does not exist.")
            rows, total = repository.list_committees_for_call(
                session,
                call_id,
                status=status.value if status is not None else None,
                degree_ids=None if access.all_records else access.degree_ids,
                limit=limit,
                offset=offset,
            )
            return CommitteeSummaryList(
                items=self._committee_summary_reads(session, rows),
                total=total,
                limit=limit,
                offset=offset,
            )

    def _committee_summary_reads(
        self,
        session: Session,
        committees: list[Committee],
    ) -> list[CommitteeSummaryRead]:
        if not committees:
            return []
        attempt_ids = {committee.attempt_id for committee in committees}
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
        student_ids = {thesis.student_id for thesis in theses.values()}
        students = {
            student.id: student
            for student in session.scalars(select(Student).where(Student.id.in_(student_ids))).all()
        }
        committee_ids = {committee.id for committee in committees}
        member_rows = session.scalars(
            select(CommitteeMember)
            .where(CommitteeMember.committee_id.in_(committee_ids))
            .order_by(CommitteeMember.committee_id, CommitteeMember.role)
        ).all()
        display_names = self._teacher_display_names(
            session,
            {member.teacher_id for member in member_rows},
        )
        members_by_committee: dict[str, list[CommitteeMemberSummaryRead]] = {}
        for member in member_rows:
            members_by_committee.setdefault(member.committee_id, []).append(
                CommitteeMemberSummaryRead(
                    id=member.id,
                    teacher_id=member.teacher_id,
                    display_name=display_names.get(
                        member.teacher_id,
                        member.teacher_id,
                    ),
                    role=CommitteeMemberRole(member.role),
                )
            )
        for members in members_by_committee.values():
            members.sort(key=lambda member: COMMITTEE_ROLES.index(member.role))
        items: list[CommitteeSummaryRead] = []
        for committee in committees:
            attempt = attempts.get(committee.attempt_id)
            thesis = theses.get(attempt.thesis_id) if attempt is not None else None
            student = students.get(thesis.student_id) if thesis is not None else None
            members = members_by_committee.get(committee.id, [])
            items.append(
                CommitteeSummaryRead(
                    id=committee.id,
                    run_id=committee.run_id,
                    attempt_id=committee.attempt_id,
                    thesis_id=thesis.id if thesis is not None else "",
                    thesis_title=thesis.title if thesis is not None else "",
                    student_id=student.id if student is not None else "",
                    student_name=(student.person.display_name if student is not None else ""),
                    term_id=committee.term_id,
                    call_id=committee.call_id,
                    status=CommitteeStatus(committee.status),
                    policy_version=committee.policy_version,
                    reused_from_committee_id=committee.reused_from_committee_id,
                    superseded_by_id=committee.superseded_by_id,
                    member_count=len(members),
                    members=members,
                    version=committee.version,
                    created_at=committee.created_at,
                    updated_at=committee.updated_at,
                )
            )
        return items

    def file_issue(
        self,
        actor: Actor,
        committee_id: str,
        payload: CommitteeIssueCreate,
        context: RequestContext,
    ) -> CommitteeIssueRead:
        self._require(actor, Permission.COMMITTEE_ISSUE)
        with self.database.write_session() as session:
            committee = repository.get_committee(session, committee_id)
            if committee is None:
                raise _not_found("The committee does not exist.")
            if committee.status != CommitteeStatus.ACTIVE.value:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_ISSUE_NOT_ACCEPTED,
                    "Only an active committee accepts issues.",
                )
            attempt = repository.get_attempt(session, committee.attempt_id)
            if attempt is None:
                raise _not_found("The enrolment attempt does not exist.")
            session.execute(
                select(ThesisAttempt.id).where(ThesisAttempt.id == attempt.id).with_for_update()
            )
            call = session.get(DefenceCall, committee.call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            teacher = session.scalar(
                select(Teacher).where(Teacher.person_id == actor.user.person_id)
            )
            if teacher is None:
                raise _forbidden("An active Teacher profile is required.")
            membership = repository.committee_member_for_teacher(
                session,
                committee_id=committee.id,
                teacher_id=teacher.id,
            )
            if membership is None:
                raise _forbidden(
                    "Only a committee member can file an issue about their own participation."
                )
            if (
                payload.committee_member_id is not None
                and payload.committee_member_id != membership.id
            ):
                raise _validation(
                    "committee_member_id",
                    "You can only file an issue about your own committee participation.",
                )

            existing_issue = session.scalar(
                select(CommitteeIssue)
                .join(Committee, Committee.id == CommitteeIssue.committee_id)
                .where(
                    Committee.attempt_id == committee.attempt_id,
                    CommitteeIssue.teacher_id == teacher.id,
                )
                .limit(1)
            )
            if existing_issue is not None:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_ISSUE_ALREADY_FILED,
                    "You have already filed an issue for this committee service.",
                )

            cutoff_date = _issue_cutoff_date(call)
            if utc_now() >= _issue_cutoff_instant(call, self.timezone):
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.COMMITTEE_ISSUE_CUTOFF_PASSED,
                    detail="The committee issue window has closed.",
                    errors=[
                        ProblemFieldError(
                            field="issue_cutoff_weeks",
                            message=str(call.issue_cutoff_weeks),
                        ),
                        ProblemFieldError(
                            field="issue_cutoff_date",
                            message=cutoff_date.isoformat(),
                        ),
                    ],
                )

            reason = payload.reason.strip()
            if not reason:
                raise _validation("reason", "A reason is required.")
            issue = CommitteeIssue(
                committee_id=committee.id,
                committee_member_id=membership.id,
                teacher_id=teacher.id,
                created_by_user_id=actor.user_id,
                reason=reason,
                status=CommitteeIssueStatus.OPEN.value,
            )
            session.add(issue)
            session.flush()
            record_audit(
                session,
                action="committee.issue.filed",
                entity_type="committee_issue",
                entity_id=issue.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "committee_id": committee.id,
                    "committee_member_id": issue.committee_member_id,
                    "teacher_id": issue.teacher_id,
                    "reason": issue.reason,
                    "status": issue.status,
                    "issue_cutoff_date": cutoff_date.isoformat(),
                },
            )
            return _issue_read(issue)

    @staticmethod
    def _replacement_diagnostic(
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

    @staticmethod
    def _member_order(members: tuple[PlannedMember, ...]) -> tuple[PlannedMember, ...]:
        return tuple(sorted(members, key=lambda member: COMMITTEE_ROLES.index(member.role)))

    @staticmethod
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

    @staticmethod
    def _teacher_load(teacher: PlannerTeacher) -> Decimal:
        return Decimal(teacher.service_count + 1) / teacher.capacity_units

    def _single_replacement_candidate_members(
        self,
        target: CommitteeTarget,
        old_members: list[CommitteeMember],
        planner_context: _PlannerContext,
        replaced_member_id: str,
        discarded_teacher_ids: set[str],
        requested_teacher_id: str | None = None,
    ) -> (
        tuple[
            list[PlannedMember],
            list[tuple[tuple[Decimal, datetime, str], PlannedMember]],
            set[str],
        ]
        | CommitteePlanDiagnostic
    ):
        old_roles = {CommitteeMemberRole(member.role): member for member in old_members}
        if len(old_roles) != len(COMMITTEE_ROLES):
            return self._replacement_diagnostic(
                target,
                "The current committee is incomplete and cannot be partially replaced.",
                ("INCOMPLETE_COMMITTEE",),
            )
        replaced = next(
            (member for member in old_members if member.id == replaced_member_id),
            None,
        )
        if replaced is None:
            return self._replacement_diagnostic(
                target,
                "The replaced committee member does not belong to this committee.",
                ("REPLACED_MEMBER_NOT_FOUND",),
            )
        replaced_role = CommitteeMemberRole(replaced.role)
        excluded_teacher_ids = {member.teacher_id for member in old_members} | discarded_teacher_ids
        planned_fixed: list[PlannedMember] = []
        fixed_violations: list[str] = []
        for role, member in old_roles.items():
            if member.id == replaced_member_id:
                continue
            teacher = planner_context.by_id.get(member.teacher_id)
            if teacher is None:
                fixed_violations.append("INACTIVE_MEMBER")
                continue
            violations = member_rule_violations(target, teacher, role)
            if violations:
                fixed_violations.extend(violations)
                continue
            planned_fixed.append(plan_member(target, teacher, role))
        if fixed_violations:
            return self._replacement_diagnostic(
                target,
                "The remaining committee members no longer satisfy the hard rules.",
                tuple(sorted(set(fixed_violations))),
            )

        candidates: list[tuple[tuple[Decimal, datetime, str], PlannedMember]] = []
        blocking: set[str] = set()
        for teacher in planner_context.teachers:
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
            members = tuple(planned_fixed + [planned])
            if not self._main_area_covered(target, members):
                blocking.add("MAIN_AREA_COVERAGE")
                continue
            candidates.append(
                (
                    (
                        self._teacher_load(teacher),
                        teacher.last_served_at or datetime.min.replace(tzinfo=UTC),
                        teacher.teacher_id,
                    ),
                    planned,
                )
            )
        return planned_fixed, candidates, blocking

    def _single_replacement_members(
        self,
        target: CommitteeTarget,
        old_members: list[CommitteeMember],
        planner_context: _PlannerContext,
        replaced_member_id: str,
        requested_teacher_id: str | None,
        discarded_teacher_ids: set[str],
    ) -> tuple[PlannedMember, ...] | CommitteePlanDiagnostic:
        candidate_result = self._single_replacement_candidate_members(
            target,
            old_members,
            planner_context,
            replaced_member_id,
            discarded_teacher_ids,
            requested_teacher_id,
        )
        if isinstance(candidate_result, CommitteePlanDiagnostic):
            return candidate_result
        planned_fixed, candidates, blocking = candidate_result
        if not candidates:
            if requested_teacher_id is not None:
                blocking.add("REQUESTED_TEACHER_INELIGIBLE")
            if not blocking:
                blocking.add("NO_ELIGIBLE_REPLACEMENT")
            return self._replacement_diagnostic(
                target,
                "No eligible teacher can replace this committee member.",
                tuple(sorted(blocking)),
            )
        _, selected = min(candidates, key=lambda item: item[0])
        return self._member_order(tuple(planned_fixed + [selected]))

    def _full_replacement_members(
        self,
        target: CommitteeTarget,
        old_members: list[CommitteeMember],
        planner_context: _PlannerContext,
        discarded_teacher_ids: set[str],
    ) -> tuple[PlannedMember, ...] | CommitteePlanDiagnostic:
        excluded_teacher_ids = {member.teacher_id for member in old_members} | discarded_teacher_ids
        teachers = tuple(
            teacher
            for teacher in planner_context.teachers
            if teacher.teacher_id not in excluded_teacher_ids
        )
        candidates = generate_candidates(target, teachers)
        if not candidates.triples:
            return self._replacement_diagnostic(
                target,
                "No eligible full replacement committee exists.",
                candidates.blocking_rules or ("NO_ELIGIBLE_REPLACEMENT",),
            )

        def key(triple: CandidateTriple) -> tuple[Any, ...]:
            loads = tuple(self._teacher_load(member) for member in triple.members)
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

        selected = min(candidates.triples, key=key)
        return self._member_order(
            (
                plan_member(
                    target,
                    selected.president,
                    CommitteeMemberRole.PRESIDENT,
                ),
                plan_member(
                    target,
                    selected.first_vocal,
                    CommitteeMemberRole.FIRST_VOCAL,
                ),
                plan_member(
                    target,
                    selected.second_vocal,
                    CommitteeMemberRole.SECOND_VOCAL,
                ),
            )
        )

    def _create_replacement_run(
        self,
        session: Session,
        *,
        actor: Actor,
        replacement: CommitteeReplacement,
        target: CommitteeTarget,
        planner_context: _PlannerContext,
        diagnostics: list[CommitteePlanDiagnostic],
        status: CommitteeRunStatus,
    ) -> CommitteeRun:
        run = CommitteeRun(
            call_id=target.call_id,
            term_id=target.term_id,
            scope=CommitteeRunScope.SINGLE_ATTEMPT.value,
            trigger=CommitteeRunTrigger.REPLACEMENT.value,
            status=status.value,
            policy_version=COMMITTEE_POLICY_VERSION,
            parameters_json=json.dumps(
                {
                    "replacement_id": replacement.id,
                    "old_committee_id": replacement.old_committee_id,
                    "old_appointment_id": replacement.old_appointment_id,
                    "mode": replacement.mode,
                    "scope": replacement.scope,
                    "reason": replacement.reason,
                },
                ensure_ascii=False,
                sort_keys=True,
            ),
            service_snapshot_json=json.dumps(
                self._service_snapshot(planner_context),
                ensure_ascii=False,
                sort_keys=True,
            ),
            availability_snapshot_json=json.dumps(
                self._availability_snapshot(planner_context),
                ensure_ascii=False,
                sort_keys=True,
            ),
            diagnostics_json=json.dumps(
                [
                    {
                        "code": diagnostic.code,
                        "attempt_id": diagnostic.attempt_id,
                        "thesis_id": diagnostic.thesis_id,
                        "message": diagnostic.message,
                        "blocking_rules": list(diagnostic.blocking_rules),
                    }
                    for diagnostic in diagnostics
                ],
                ensure_ascii=False,
                sort_keys=True,
            ),
            requested_by_user_id=actor.user_id,
            started_at=utc_now(),
            completed_at=utc_now(),
        )
        session.add(run)
        session.flush()
        return run

    def _committee_planning_context(
        self,
        session: Session,
        committee_id: str,
    ) -> tuple[
        Committee, ThesisAttempt, Thesis, Term, DefenceCall, CommitteeTarget, _PlannerContext
    ]:
        committee = repository.get_committee(session, committee_id)
        if committee is None:
            raise _not_found("The replaced committee does not exist.")
        attempt = repository.get_attempt(session, committee.attempt_id)
        if attempt is None:
            raise _not_found("The enrolment attempt does not exist.")
        thesis = self._thesis_for_attempt(session, attempt)
        term = repository.get_term(session, committee.term_id)
        if term is None:
            raise _not_found("The term does not exist.")
        call = session.get(DefenceCall, committee.call_id)
        if call is None:
            raise _not_found("The defence call does not exist.")
        target = self._target_for_attempts(session, [attempt], call, term)[attempt.id]
        planner_context = self._planner_context(session, term, call)
        return committee, attempt, thesis, term, call, target, planner_context

    def _replacement_context(
        self,
        session: Session,
        replacement: CommitteeReplacement,
    ) -> tuple[
        Committee, ThesisAttempt, Thesis, Term, DefenceCall, CommitteeTarget, _PlannerContext
    ]:
        return self._committee_planning_context(session, replacement.old_committee_id)

    def _resolve_replacement_mode(
        self,
        session: Session,
        committee: Committee,
        requested_mode: CommitteeReplacementMode | None,
    ) -> tuple[CommitteeReplacementMode, DefenceAppointment | None]:
        appointment = _active_appointment(session, committee.attempt_id)
        mode = requested_mode
        if mode is None:
            mode = (
                CommitteeReplacementMode.POST_SCHEDULING_FIXED
                if appointment is not None
                else CommitteeReplacementMode.PRE_SCHEDULING
            )
        if mode is CommitteeReplacementMode.PRE_SCHEDULING:
            _require_no_active_appointment(session, committee.attempt_id)
            return mode, None
        if appointment is None:
            raise _validation(
                "mode",
                "A post-scheduling replacement requires an active appointment.",
            )
        if appointment.committee_id != committee.id:
            raise _problem(
                409,
                ErrorCode.COMMITTEE_REPLACEMENT_NOT_ACCEPTED,
                "The active appointment belongs to a different committee.",
            )
        if scheduling_repository.active_run_for_call(session, committee.call_id) is not None:
            raise _problem(
                409,
                ErrorCode.SCHEDULING_RUN_IN_PROGRESS,
                "A scheduling run is in progress for this defence call.",
            )
        return mode, appointment

    def _resolve_replacement_target(
        self,
        session: Session,
        committee: Committee,
        *,
        scope: CommitteeReplacementScope,
        replaced_committee_member_id: str | None,
        requested_teacher_id: str | None,
    ) -> CommitteeMember | None:
        replaced_member = None
        if scope is CommitteeReplacementScope.SINGLE_MEMBER:
            if replaced_committee_member_id is None:
                raise _validation(
                    "replaced_committee_member_id",
                    "A single-member replacement requires a committee member.",
                )
            replaced_member = session.scalar(
                select(CommitteeMember).where(
                    CommitteeMember.id == replaced_committee_member_id,
                    CommitteeMember.committee_id == committee.id,
                )
            )
            if replaced_member is None:
                raise _validation(
                    "replaced_committee_member_id",
                    "The member does not belong to this committee.",
                )
        elif replaced_committee_member_id is not None or requested_teacher_id is not None:
            raise _validation(
                "scope",
                "A full-committee replacement does not accept a member or teacher.",
            )

        if requested_teacher_id is not None:
            teacher = session.get(Teacher, requested_teacher_id)
            if teacher is None or teacher.status != RecordStatus.ACTIVE.value:
                raise _validation(
                    "requested_teacher_id",
                    "The requested teacher is not active.",
                )
        return replaced_member

    def _pending_replacement_for_committee(
        self,
        session: Session,
        committee_id: str,
    ) -> CommitteeReplacement | None:
        return session.scalar(
            select(CommitteeReplacement)
            .where(
                CommitteeReplacement.old_committee_id == committee_id,
                CommitteeReplacement.status == CommitteeReplacementStatus.PENDING.value,
            )
            .limit(1)
        )

    def _discarded_teacher_ids(
        self,
        session: Session,
        committee: Committee,
    ) -> set[str]:
        """Teachers removed from this committee lineage by completed replacements."""

        discarded: set[str] = set()
        seen: set[str] = set()
        current = committee
        while current.id not in seen:
            seen.add(current.id)
            prior = session.scalar(
                select(CommitteeReplacement)
                .where(
                    CommitteeReplacement.new_committee_id == current.id,
                    CommitteeReplacement.status == CommitteeReplacementStatus.COMPLETED.value,
                )
                .order_by(
                    CommitteeReplacement.created_at.desc(),
                    CommitteeReplacement.id.desc(),
                )
                .limit(1)
            )
            if prior is None:
                break
            prior_committee = repository.get_committee(session, prior.old_committee_id)
            if prior_committee is None:
                break
            old_teacher_ids = {
                member.teacher_id for member in repository.list_members(session, prior_committee.id)
            }
            current_teacher_ids = {
                member.teacher_id for member in repository.list_members(session, current.id)
            }
            discarded.update(old_teacher_ids - current_teacher_ids)
            current = prior_committee
        return discarded

    def list_replacement_candidates(
        self,
        actor: Actor,
        committee_id: str,
        *,
        replaced_member_id: str,
        mode: CommitteeReplacementMode | None,
        search: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> CommitteeReplacementCandidateList:
        self._require(actor, Permission.COMMITTEE_REPLACE)
        with self.database.read_session() as session:
            (
                committee,
                attempt,
                thesis,
                term,
                call,
                target,
                planner_context,
            ) = self._committee_planning_context(session, committee_id)
            del attempt, thesis, term
            if committee.status != CommitteeStatus.ACTIVE.value:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_NOT_ACCEPTED,
                    "Only an active committee can be replaced.",
                )
            old_members = repository.list_members(session, committee.id)
            replaced = next(
                (member for member in old_members if member.id == replaced_member_id),
                None,
            )
            if replaced is None:
                raise _validation(
                    "replaced_member_id",
                    "The member does not belong to this committee.",
                )
            resolved_mode, appointment = self._resolve_replacement_mode(
                session,
                committee,
                mode,
            )
            discarded_teacher_ids = self._discarded_teacher_ids(session, committee)
            if resolved_mode is CommitteeReplacementMode.PRE_SCHEDULING:
                candidate_result = self._single_replacement_candidate_members(
                    target,
                    old_members,
                    planner_context,
                    replaced_member_id,
                    discarded_teacher_ids,
                )
                if isinstance(candidate_result, CommitteePlanDiagnostic):
                    member_sets: list[tuple[PlannedMember, ...]] = []
                else:
                    planned_fixed, candidates, _ = candidate_result
                    member_sets = [
                        self._member_order(tuple(planned_fixed + [planned]))
                        for _, planned in candidates
                    ]
            else:
                member_sets, _ = single_member_candidates(
                    target,
                    old_members,
                    planner_context.teachers,
                    replaced_member_id,
                    discarded_teacher_ids,
                )
                if (
                    resolved_mode is CommitteeReplacementMode.POST_SCHEDULING_FIXED
                    and appointment is not None
                ):
                    member_sets = fixed_replacement_candidates(
                        session,
                        call=call,
                        target=target,
                        appointment=appointment,
                        member_sets=member_sets,
                    )

            replaced_role = CommitteeMemberRole(replaced.role)
            candidate_ids = {
                member.teacher_id
                for members in member_sets
                for member in members
                if member.role == replaced_role
            }
            if not candidate_ids:
                return CommitteeReplacementCandidateList(items=[], total=0)
            teachers = session.scalars(select(Teacher).where(Teacher.id.in_(candidate_ids))).all()
            items = [
                CommitteeReplacementCandidateRead(
                    teacher_id=teacher.id,
                    display_name=teacher.person.display_name,
                    email=teacher.person.email,
                )
                for teacher in teachers
            ]
            items.sort(key=lambda item: item.display_name.casefold())
            if search and search.strip():
                needle = search.strip().casefold()
                items = [
                    item
                    for item in items
                    if needle in item.display_name.casefold() or needle in item.email.casefold()
                ]
            total = len(items)
            page = items[offset : offset + limit]
            return CommitteeReplacementCandidateList(items=page, total=total)

    def accept_issue(
        self,
        actor: Actor,
        issue_id: str,
        payload: CommitteeIssueDecision,
        context: RequestContext,
    ) -> CommitteeIssueDecisionRead:
        self._require(actor, Permission.COMMITTEE_ISSUE_DECIDE)
        with self.database.write_session() as session:
            issue = repository.get_issue(session, issue_id)
            if issue is None:
                raise _not_found("The committee issue does not exist.")
            session.execute(
                select(CommitteeIssue.id).where(CommitteeIssue.id == issue.id).with_for_update()
            )
            if issue.version != payload.version:
                raise _stale()
            if issue.status != CommitteeIssueStatus.OPEN.value:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_ISSUE_NOT_OPEN,
                    "Only an open issue can be accepted.",
                )
            committee = repository.get_committee(session, issue.committee_id)
            if committee is None:
                raise _not_found("The committee does not exist.")
            session.execute(
                select(Committee.id).where(Committee.id == committee.id).with_for_update()
            )
            if committee.status != CommitteeStatus.ACTIVE.value:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_ISSUE_NOT_ACCEPTED,
                    "Only an active committee can be changed.",
                )
            if issue.committee_member_id is None:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_NOT_ACCEPTED,
                    "The issue has no filing committee member.",
                )
            replaced_member = session.scalar(
                select(CommitteeMember).where(
                    CommitteeMember.id == issue.committee_member_id,
                    CommitteeMember.committee_id == committee.id,
                )
            )
            if replaced_member is None:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_NOT_ACCEPTED,
                    "The filing member no longer belongs to the committee.",
                )
            existing = session.scalar(
                select(CommitteeReplacement)
                .where(CommitteeReplacement.issue_id == issue.id)
                .limit(1)
            )
            if existing is not None:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_ALREADY_PENDING,
                    "The issue already has a replacement.",
                )
            if self._pending_replacement_for_committee(session, committee.id) is not None:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_ALREADY_PENDING,
                    "A replacement is already pending for this committee.",
                )

            mode, appointment = self._resolve_replacement_mode(
                session,
                committee,
                None,
            )
            now = utc_now()
            replacement = CommitteeReplacement(
                issue_id=issue.id,
                old_committee_id=committee.id,
                old_appointment_id=appointment.id if appointment is not None else None,
                mode=mode.value,
                scope=CommitteeReplacementScope.SINGLE_MEMBER.value,
                replaced_committee_member_id=replaced_member.id,
                requested_teacher_id=None,
                status=CommitteeReplacementStatus.PENDING.value,
                reason=issue.reason,
                requested_by_user_id=actor.user_id,
            )
            session.add(replacement)
            issue.status = CommitteeIssueStatus.REPLACEMENT_PENDING.value
            issue.decided_by_user_id = actor.user_id
            issue.decided_at = now
            issue.decision_reason = None
            session.flush()
            record_audit(
                session,
                action="committee.issue.accepted",
                entity_type="committee_issue",
                entity_id=issue.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "status": issue.status,
                    "replacement_id": replacement.id,
                    "committee_id": committee.id,
                },
            )
            record_audit(
                session,
                action="committee.replacement.requested",
                entity_type="committee_replacement",
                entity_id=replacement.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "old_committee_id": committee.id,
                    "old_appointment_id": replacement.old_appointment_id,
                    "mode": replacement.mode,
                    "issue_id": replacement.issue_id,
                    "scope": replacement.scope,
                    "replaced_committee_member_id": replacement.replaced_committee_member_id,
                    "reason": replacement.reason,
                    "status": replacement.status,
                },
            )
            replacement = self._execute_replacement(
                session,
                actor,
                replacement,
                context,
                decision_reason=None,
            )
            return CommitteeIssueDecisionRead(
                issue=_issue_read(issue),
                replacement=self._replacement_read(session, replacement),
            )

    def dismiss_issue(
        self,
        actor: Actor,
        issue_id: str,
        payload: CommitteeIssueDismiss,
        context: RequestContext,
    ) -> CommitteeIssueRead:
        self._require(actor, Permission.COMMITTEE_ISSUE_DECIDE)
        with self.database.write_session() as session:
            issue = repository.get_issue(session, issue_id)
            if issue is None:
                raise _not_found("The committee issue does not exist.")
            session.execute(
                select(CommitteeIssue.id).where(CommitteeIssue.id == issue.id).with_for_update()
            )
            if issue.version != payload.version:
                raise _stale()
            if issue.status != CommitteeIssueStatus.OPEN.value:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_ISSUE_NOT_OPEN,
                    "Only an open issue can be dismissed.",
                )
            reason = (payload.reason or "").strip() or None
            issue.status = CommitteeIssueStatus.DISMISSED.value
            issue.decided_by_user_id = actor.user_id
            issue.decided_at = utc_now()
            issue.decision_reason = reason
            record_audit(
                session,
                action="committee.issue.dismissed",
                entity_type="committee_issue",
                entity_id=issue.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "status": issue.status,
                    "decision_reason": reason,
                    "cause": "VICE_DECISION",
                },
            )
            _notify_issue_dismissed(
                session,
                actor=actor,
                context=context,
                issue=issue,
                replacement_failed=False,
                reason=reason,
            )
            session.flush()
            return _issue_read(issue)

    def create_replacement(
        self,
        actor: Actor,
        committee_id: str,
        payload: CommitteeReplacementCreate,
        context: RequestContext,
    ) -> CommitteeReplacementRead:
        self._require(actor, Permission.COMMITTEE_REPLACE)
        with self.database.write_session() as session:
            committee = repository.get_committee(session, committee_id)
            if committee is None:
                raise _not_found("The committee does not exist.")
            session.execute(
                select(Committee.id).where(Committee.id == committee.id).with_for_update()
            )
            if committee.status != CommitteeStatus.ACTIVE.value:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_NOT_ACCEPTED,
                    "Only an active committee accepts a replacement.",
                )
            if payload.issue_id is not None:
                raise _validation(
                    "issue_id",
                    "Issue-linked replacements are created by accepting an issue.",
                )
            if self._pending_replacement_for_committee(session, committee.id) is not None:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_ALREADY_PENDING,
                    "A replacement is already pending for this committee.",
                )
            mode, appointment = self._resolve_replacement_mode(
                session,
                committee,
                payload.mode,
            )
            replaced_member = self._resolve_replacement_target(
                session,
                committee,
                scope=payload.scope,
                replaced_committee_member_id=payload.replaced_committee_member_id,
                requested_teacher_id=payload.requested_teacher_id,
            )
            reason = payload.reason.strip()
            if not reason:
                raise _validation("reason", "A reason is required.")
            replacement = CommitteeReplacement(
                issue_id=None,
                old_committee_id=committee.id,
                old_appointment_id=appointment.id if appointment is not None else None,
                mode=mode.value,
                scope=payload.scope.value,
                replaced_committee_member_id=(
                    replaced_member.id if replaced_member is not None else None
                ),
                requested_teacher_id=payload.requested_teacher_id,
                status=CommitteeReplacementStatus.PENDING.value,
                reason=reason,
                requested_by_user_id=actor.user_id,
            )
            session.add(replacement)
            session.flush()
            record_audit(
                session,
                action="committee.replacement.requested",
                entity_type="committee_replacement",
                entity_id=replacement.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "old_committee_id": committee.id,
                    "old_appointment_id": replacement.old_appointment_id,
                    "mode": replacement.mode,
                    "issue_id": replacement.issue_id,
                    "scope": replacement.scope,
                    "replaced_committee_member_id": replacement.replaced_committee_member_id,
                    "requested_teacher_id": replacement.requested_teacher_id,
                    "reason": replacement.reason,
                    "status": replacement.status,
                },
            )
            replacement = self._execute_replacement(
                session,
                actor,
                replacement,
                context,
                decision_reason=None,
            )
            return self._replacement_read(session, replacement)

    def retry_replacement(
        self,
        actor: Actor,
        replacement_id: str,
        payload: CommitteeReplacementRetry,
        context: RequestContext,
    ) -> CommitteeReplacementRead:
        self._require(actor, Permission.COMMITTEE_REPLACE)
        with self.database.write_session() as session:
            replacement = repository.get_replacement(session, replacement_id)
            if replacement is None:
                raise _not_found("The committee replacement does not exist.")
            session.execute(
                select(CommitteeReplacement.id)
                .where(CommitteeReplacement.id == replacement.id)
                .with_for_update()
            )
            if replacement.version != payload.version:
                raise _stale()
            if replacement.status != CommitteeReplacementStatus.PENDING.value:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_NOT_PENDING,
                    "Only a pending replacement can be retried.",
                )
            if payload.mode is not None:
                current_mode = CommitteeReplacementMode(replacement.mode)
                if payload.mode is not current_mode:
                    if (
                        current_mode is CommitteeReplacementMode.POST_SCHEDULING_FIXED
                        and payload.mode is CommitteeReplacementMode.POST_SCHEDULING_MOVABLE
                    ):
                        replacement.mode = payload.mode.value
                    else:
                        raise _problem(
                            409,
                            ErrorCode.COMMITTEE_REPLACEMENT_MODE_CHANGE_NOT_ALLOWED,
                            "The replacement mode cannot change that way.",
                        )
            replacement = self._execute_replacement(
                session,
                actor,
                replacement,
                context,
                decision_reason=None,
            )
            return self._replacement_read(session, replacement)

    def reject_replacement(
        self,
        actor: Actor,
        replacement_id: str,
        payload: CommitteeReplacementReject,
        context: RequestContext,
    ) -> CommitteeReplacementRead:
        self._require(actor, Permission.COMMITTEE_REPLACE)
        with self.database.write_session() as session:
            replacement = repository.get_replacement(session, replacement_id)
            if replacement is None:
                raise _not_found("The committee replacement does not exist.")
            session.execute(
                select(CommitteeReplacement.id)
                .where(CommitteeReplacement.id == replacement.id)
                .with_for_update()
            )
            if replacement.version != payload.version:
                raise _stale()
            if replacement.status != CommitteeReplacementStatus.PENDING.value:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_NOT_PENDING,
                    "Only a pending replacement can be rejected.",
                )
            note = (payload.reason or "").strip() or None
            replacement.status = CommitteeReplacementStatus.REJECTED.value
            replacement.decision_reason = note
            if replacement.issue_id is not None:
                issue = repository.get_issue(session, replacement.issue_id)
                if issue is not None and issue.status in (
                    CommitteeIssueStatus.OPEN.value,
                    CommitteeIssueStatus.REPLACEMENT_PENDING.value,
                ):
                    issue.status = CommitteeIssueStatus.DISMISSED.value
                    record_audit(
                        session,
                        action="committee.issue.dismissed",
                        entity_type="committee_issue",
                        entity_id=issue.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        after={
                            "status": issue.status,
                            "replacement_id": replacement.id,
                            "cause": "REPLACEMENT_REJECTED",
                        },
                    )
                    _notify_issue_dismissed(
                        session,
                        actor=actor,
                        context=context,
                        issue=issue,
                        replacement_failed=True,
                        reason=note,
                    )
            record_audit(
                session,
                action="committee.replacement.rejected",
                entity_type="committee_replacement",
                entity_id=replacement.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "status": replacement.status,
                    "decision_reason": note,
                },
            )
            self._close_reconciliation_items(
                session,
                replacement=replacement,
                actor=actor,
                context=context,
                status=RegistrarTaskItemStatus.CANCELLED,
            )
            session.flush()
            return self._replacement_read(session, replacement)

    def _execute_replacement(
        self,
        session: Session,
        actor: Actor,
        replacement: CommitteeReplacement,
        context: RequestContext,
        *,
        decision_reason: str | None,
    ) -> CommitteeReplacement:
        committee, attempt, thesis, term, call, target, planner_context = self._replacement_context(
            session, replacement
        )
        del thesis
        if committee.status != CommitteeStatus.ACTIVE.value:
            raise _problem(
                409,
                ErrorCode.COMMITTEE_REPLACEMENT_NOT_ACCEPTED,
                "Only an active committee can be replaced.",
            )
        mode = CommitteeReplacementMode(replacement.mode)
        appointment: DefenceAppointment | None = None
        old_members = repository.list_members(session, committee.id)
        discarded_teacher_ids = self._discarded_teacher_ids(session, committee)
        selected: tuple[PlannedMember, ...] | ReplacementSelection | CommitteePlanDiagnostic
        if mode is CommitteeReplacementMode.PRE_SCHEDULING:
            _require_no_active_appointment(session, committee.attempt_id)
            if replacement.scope == CommitteeReplacementScope.SINGLE_MEMBER.value:
                selected = self._single_replacement_members(
                    target,
                    old_members,
                    planner_context,
                    replacement.replaced_committee_member_id or "",
                    replacement.requested_teacher_id,
                    discarded_teacher_ids,
                )
            else:
                selected = self._full_replacement_members(
                    target,
                    old_members,
                    planner_context,
                    discarded_teacher_ids,
                )
        else:
            if replacement.old_appointment_id is None:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_NOT_PENDING,
                    "The replacement has no linked defence appointment.",
                )
            appointment = session.get(
                DefenceAppointment,
                replacement.old_appointment_id,
            )
            if appointment is None:
                raise _not_found("The defence appointment does not exist.")
            if appointment.state not in (
                DefenceAppointmentState.PROVISIONAL.value,
                DefenceAppointmentState.CONFIRMED.value,
            ):
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_NOT_PENDING,
                    "Only an active defence appointment can be replaced.",
                )
            if appointment.committee_id != committee.id:
                raise _problem(
                    409,
                    ErrorCode.COMMITTEE_REPLACEMENT_NOT_ACCEPTED,
                    "The defence appointment belongs to a different committee.",
                )
            if scheduling_repository.active_run_for_call(session, call.id) is not None:
                raise _problem(
                    409,
                    ErrorCode.SCHEDULING_RUN_IN_PROGRESS,
                    "A scheduling run is in progress for this defence call.",
                )
            if mode is CommitteeReplacementMode.POST_SCHEDULING_MOVABLE:
                selected = select_movable_replacement(
                    session,
                    call=call,
                    target=target,
                    old_members=old_members,
                    teachers=planner_context.teachers,
                    replaced_member_id=replacement.replaced_committee_member_id,
                    requested_teacher_id=replacement.requested_teacher_id,
                    scope=CommitteeReplacementScope(replacement.scope),
                    appointment=appointment,
                    discarded_teacher_ids=discarded_teacher_ids,
                )
            else:
                selected = select_fixed_replacement(
                    session,
                    call=call,
                    target=target,
                    old_members=old_members,
                    teachers=planner_context.teachers,
                    replaced_member_id=replacement.replaced_committee_member_id,
                    requested_teacher_id=replacement.requested_teacher_id,
                    scope=CommitteeReplacementScope(replacement.scope),
                    appointment=appointment,
                    discarded_teacher_ids=discarded_teacher_ids,
                )

        if isinstance(selected, CommitteePlanDiagnostic):
            run = self._create_replacement_run(
                session,
                actor=actor,
                replacement=replacement,
                target=target,
                planner_context=planner_context,
                diagnostics=[selected],
                status=CommitteeRunStatus.PARTIAL,
            )
            replacement.diagnostics_json = json.dumps(
                [
                    {
                        "code": selected.code,
                        "attempt_id": selected.attempt_id,
                        "thesis_id": selected.thesis_id,
                        "message": selected.message,
                        "blocking_rules": list(selected.blocking_rules),
                    }
                ],
                ensure_ascii=False,
                sort_keys=True,
            )
            replacement.revalidation_json = json.dumps(
                {
                    "scope": replacement.scope,
                    "mode": replacement.mode,
                    "old_appointment_id": replacement.old_appointment_id,
                    "blocking_rules": list(selected.blocking_rules),
                },
                ensure_ascii=False,
                sort_keys=True,
            )
            replacement.run_id = run.id
            replacement.decision_reason = decision_reason
            self._create_reconciliation_task(
                session,
                run=run,
                diagnostics=[selected],
                attempt_by_id={attempt.id: attempt},
                calls={call.id: call},
                term=term,
                actor=actor,
                context=context,
            )
            record_audit(
                session,
                action="committee.replacement.diagnostics",
                entity_type="committee_replacement",
                entity_id=replacement.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "run_id": run.id,
                    "old_appointment_id": replacement.old_appointment_id,
                    "blocking_rules": list(selected.blocking_rules),
                },
            )
            session.flush()
            return replacement

        selected_members = (
            selected.members if isinstance(selected, ReplacementSelection) else selected
        )
        placement = selected if isinstance(selected, ReplacementSelection) else None
        run = self._create_replacement_run(
            session,
            actor=actor,
            replacement=replacement,
            target=target,
            planner_context=planner_context,
            diagnostics=[],
            status=CommitteeRunStatus.COMPLETED,
        )
        committee.status = CommitteeStatus.SUPERSEDED.value
        session.flush()
        now = utc_now()
        new_committee = self._write_committee(
            session,
            run=run,
            target=target,
            members=selected_members,
            reused_from_committee_id=None,
            actor=actor,
            context=context,
            sync_dossier=False,
        )
        sync_replacement_dossier_grants(
            session,
            attempt_id=target.attempt_id,
            old_committee_id=committee.id,
            new_committee=new_committee,
            replacement_id=replacement.id,
            actor_user_id=actor.user_id,
            at=now,
            request_id=context.request_id,
            ip_address=context.ip_address,
        )
        committee.superseded_by_id = new_committee.id
        previous_slot_id = appointment.slot_id if appointment is not None else None
        previous_room_id = appointment.room_id if appointment is not None else None
        new_appointment: DefenceAppointment | None = None
        if appointment is not None:
            assert placement is not None
            previous_state = appointment.state
            previous_confirmed_by = appointment.confirmed_by_user_id
            previous_confirmed_at = appointment.confirmed_at
            appointment.state = DefenceAppointmentState.SUPERSEDED.value
            appointment.updated_at = now
            session.flush()
            new_appointment = DefenceAppointment(
                attempt_id=appointment.attempt_id,
                committee_id=new_committee.id,
                call_id=appointment.call_id,
                slot_id=placement.slot_id,
                room_id=placement.room_id,
                run_id=None,
                state=previous_state,
                source=DefenceAppointmentSource.REPLACEMENT.value,
                pinned=previous_state == DefenceAppointmentState.CONFIRMED.value,
                confirmed_by_user_id=(
                    previous_confirmed_by
                    if previous_state == DefenceAppointmentState.CONFIRMED.value
                    else None
                ),
                confirmed_at=(
                    previous_confirmed_at
                    if previous_state == DefenceAppointmentState.CONFIRMED.value
                    else None
                ),
                created_at=now,
                updated_at=now,
            )
            session.add(new_appointment)
            session.flush()
            appointment.superseded_by_id = new_appointment.id
            replacement.new_appointment_id = new_appointment.id
            if new_appointment.state == DefenceAppointmentState.CONFIRMED.value:
                scheduling_calendar.record_defence_calendar_change(
                    session,
                    attempt_id=target.attempt_id,
                    appointment_id=new_appointment.id,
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
                after={"superseded_by_id": new_appointment.id},
            )
            record_audit(
                session,
                action="defence.appointment.created",
                entity_type="defence_appointment",
                entity_id=new_appointment.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "replacement_id": replacement.id,
                    "slot_id": new_appointment.slot_id,
                    "room_id": new_appointment.room_id,
                    "source": new_appointment.source,
                },
            )
            record_audit(
                session,
                action="defence.appointment.replaced",
                entity_type="defence_appointment",
                entity_id=new_appointment.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                reason=replacement.reason,
                after={
                    "replacement_id": replacement.id,
                    "old_appointment_id": appointment.id,
                    "old_committee_id": committee.id,
                    "new_committee_id": new_committee.id,
                    "slot_id": new_appointment.slot_id,
                    "room_id": new_appointment.room_id,
                    "slot_preserved": new_appointment.slot_id == previous_slot_id,
                    "room_preserved": new_appointment.room_id == previous_room_id,
                },
            )
        replacement.status = CommitteeReplacementStatus.COMPLETED.value
        replacement.new_committee_id = new_committee.id
        replacement.run_id = run.id
        replacement.completed_by_user_id = actor.user_id
        replacement.completed_at = utc_now()
        replacement.decision_reason = decision_reason
        revalidation: dict[str, Any] = {
            "scope": replacement.scope,
            "mode": replacement.mode,
            "old_committee_id": committee.id,
            "new_committee_id": new_committee.id,
            "members": [
                {
                    "teacher_id": member.teacher_id,
                    "role": member.role.value,
                    "rules": member.rule_trace,
                }
                for member in selected_members
            ],
        }
        if new_appointment is not None:
            revalidation.update(
                {
                    "old_appointment_id": appointment.id if appointment is not None else None,
                    "new_appointment_id": new_appointment.id,
                    "slot_id": new_appointment.slot_id,
                    "room_id": new_appointment.room_id,
                    "slot_preserved": new_appointment.slot_id == previous_slot_id,
                    "room_preserved": new_appointment.room_id == previous_room_id,
                }
            )
        replacement.revalidation_json = json.dumps(
            revalidation,
            ensure_ascii=False,
            sort_keys=True,
        )
        replacement.diagnostics_json = "[]"
        if replacement.issue_id is not None:
            issue = repository.get_issue(session, replacement.issue_id)
            if issue is not None and issue.status in (
                CommitteeIssueStatus.OPEN.value,
                CommitteeIssueStatus.REPLACEMENT_PENDING.value,
            ):
                issue.status = CommitteeIssueStatus.RESOLVED.value
                record_audit(
                    session,
                    action="committee.issue.resolved",
                    entity_type="committee_issue",
                    entity_id=issue.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={
                        "replacement_id": replacement.id,
                        "committee_id": new_committee.id,
                    },
                )
        record_audit(
            session,
            action="committee.superseded",
            entity_type="committee",
            entity_id=committee.id,
            actor_user_id=actor.user_id,
            request_id=context.request_id,
            ip_address=context.ip_address,
            after={"superseded_by_id": new_committee.id, "run_id": run.id},
        )
        record_audit(
            session,
            action="committee.replacement.completed",
            entity_type="committee_replacement",
            entity_id=replacement.id,
            actor_user_id=actor.user_id,
            request_id=context.request_id,
            ip_address=context.ip_address,
            after={
                "run_id": run.id,
                "new_committee_id": new_committee.id,
                "old_appointment_id": replacement.old_appointment_id,
                "new_appointment_id": replacement.new_appointment_id,
                "decision_reason": decision_reason,
            },
        )
        session.flush()
        if new_appointment is not None:
            candidate = booking_for(session, new_appointment)
            existing = load_bookings(
                session,
                states=(
                    DefenceAppointmentState.PROVISIONAL.value,
                    DefenceAppointmentState.CONFIRMED.value,
                ),
                exclude_ids={new_appointment.id},
            )
            rules = validate_candidates(
                session,
                call=call,
                candidates=[candidate],
                existing_bookings=existing,
                ignored_ids=set(),
            ).get(new_appointment.id, ())
            if rules:
                raise appointment_rules_error(
                    ErrorCode.APPOINTMENT_CONSTRAINT_VIOLATED,
                    rules,
                    "The replacement no longer satisfies the scheduling constraints.",
                )
        _notify_committee_replacement(
            session,
            actor=actor,
            context=context,
            replacement=replacement,
            appointment=new_appointment,
            old_members=old_members,
            new_members=selected_members,
        )
        self._close_reconciliation_items(
            session,
            replacement=replacement,
            actor=actor,
            context=context,
            status=RegistrarTaskItemStatus.APPLIED,
        )
        session.flush()
        return replacement

    def _close_reconciliation_items(
        self,
        session: Session,
        *,
        replacement: CommitteeReplacement,
        actor: Actor,
        context: RequestContext,
        status: RegistrarTaskItemStatus,
    ) -> None:
        run_ids: set[str] = set()
        if replacement.run_id is not None:
            run_ids.add(replacement.run_id)
        for run in session.scalars(
            select(CommitteeRun).where(
                CommitteeRun.trigger == CommitteeRunTrigger.REPLACEMENT.value,
                CommitteeRun.parameters_json.like(f'%"replacement_id": "{replacement.id}"%'),
            )
        ).all():
            run_ids.add(run.id)
        if not run_ids:
            return
        items = list(
            session.scalars(
                select(RegistrarTaskItem).where(
                    or_(
                        *[
                            RegistrarTaskItem.external_reference.like(f"committee-run:{run_id}:%")
                            for run_id in run_ids
                        ]
                    ),
                    RegistrarTaskItem.status == RegistrarTaskItemStatus.PENDING.value,
                )
            ).all()
        )
        for item in items:
            update_task_item_status(
                session,
                item,
                status=status,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
        for task_id in {item.task_id for item in items}:
            remaining = session.scalar(
                select(func.count())
                .select_from(RegistrarTaskItem)
                .where(
                    RegistrarTaskItem.task_id == task_id,
                    RegistrarTaskItem.status == RegistrarTaskItemStatus.PENDING.value,
                )
            )
            if not remaining:
                task = session.get(RegistrarTask, task_id)
                if task is not None and task.status in (
                    RegistrarTaskStatus.PENDING.value,
                    RegistrarTaskStatus.CLAIMED.value,
                ):
                    task.status = RegistrarTaskStatus.COMPLETED.value

    def _replacement_read(
        self,
        session: Session,
        replacement: CommitteeReplacement,
    ) -> CommitteeReplacementRead:
        old_committee = (
            repository.get_committee(session, replacement.old_committee_id)
            if replacement.old_committee_id
            else None
        )
        new_committee = (
            repository.get_committee(session, replacement.new_committee_id)
            if replacement.new_committee_id
            else None
        )
        issue = (
            repository.get_issue(session, replacement.issue_id) if replacement.issue_id else None
        )
        return CommitteeReplacementRead(
            id=replacement.id,
            issue_id=replacement.issue_id,
            issue=_issue_read(issue) if issue is not None else None,
            old_committee_id=replacement.old_committee_id,
            new_committee_id=replacement.new_committee_id,
            old_appointment_id=replacement.old_appointment_id,
            new_appointment_id=replacement.new_appointment_id,
            run_id=replacement.run_id,
            mode=CommitteeReplacementMode(replacement.mode),
            scope=CommitteeReplacementScope(replacement.scope),
            replaced_committee_member_id=replacement.replaced_committee_member_id,
            requested_teacher_id=replacement.requested_teacher_id,
            requested_teacher_name=_teacher_name(session, replacement.requested_teacher_id),
            status=CommitteeReplacementStatus(replacement.status),
            reason=replacement.reason,
            decision_reason=replacement.decision_reason,
            requested_by_user_id=replacement.requested_by_user_id,
            completed_by_user_id=replacement.completed_by_user_id,
            completed_at=replacement.completed_at,
            revalidation=_json_dict(replacement.revalidation_json),
            diagnostics=[
                CommitteeDiagnosticRead.model_validate(item)
                for item in json.loads(replacement.diagnostics_json)
            ],
            old_committee=(
                self._committee_read(session, old_committee) if old_committee is not None else None
            ),
            new_committee=(
                self._committee_read(session, new_committee) if new_committee is not None else None
            ),
            version=replacement.version,
            created_at=replacement.created_at,
            updated_at=replacement.updated_at,
        )

    def get_replacement(
        self,
        actor: Actor,
        replacement_id: str,
    ) -> CommitteeReplacementRead:
        self._require(actor, Permission.COMMITTEE_READ)
        with self.database.read_session() as session:
            replacement = repository.get_replacement(session, replacement_id)
            if replacement is None:
                raise _not_found("The committee replacement does not exist.")
            old_committee = repository.get_committee(
                session,
                replacement.old_committee_id,
            )
            if old_committee is None:
                raise _not_found("The replaced committee does not exist.")
            attempt = repository.get_attempt(session, old_committee.attempt_id)
            if attempt is None:
                raise _not_found("The enrolment attempt does not exist.")
            thesis = self._thesis_for_attempt(session, attempt)
            allowed = self._can_read_committee(
                actor,
                session,
                old_committee,
                attempt,
                thesis,
            )
            if not allowed and replacement.new_committee_id is not None:
                new_committee = repository.get_committee(
                    session,
                    replacement.new_committee_id,
                )
                if new_committee is not None:
                    new_attempt = repository.get_attempt(
                        session,
                        new_committee.attempt_id,
                    )
                    if new_attempt is not None:
                        new_thesis = self._thesis_for_attempt(session, new_attempt)
                        allowed = self._can_read_committee(
                            actor,
                            session,
                            new_committee,
                            new_attempt,
                            new_thesis,
                        )
            if not allowed:
                raise _forbidden("You cannot read this committee replacement.")
            return self._replacement_read(session, replacement)

    def list_my_committees(
        self,
        actor: Actor,
        *,
        limit: int,
        offset: int,
    ) -> MyCommitteeList:
        self._require(actor, Permission.COMMITTEE_READ)
        with self.database.read_session() as session:
            teacher = session.scalar(
                select(Teacher).where(Teacher.person_id == actor.user.person_id)
            )
            student = people_repository.get_student_by_person_id(
                session,
                actor.user.person_id,
            )
            entries: list[tuple[Committee, CommitteeMember | None]] = []
            seen: set[str] = set()
            if teacher is not None:
                for committee, committee_member in repository.committees_for_teacher(
                    session,
                    teacher.id,
                ):
                    if committee.id not in seen:
                        entries.append((committee, committee_member))
                        seen.add(committee.id)
            if student is not None:
                for committee in repository.committees_for_student(
                    session,
                    student.id,
                ):
                    if committee.id not in seen:
                        entries.append((committee, None))
                        seen.add(committee.id)

            entries.sort(
                key=lambda item: (
                    item[0].status != CommitteeStatus.ACTIVE.value,
                    -item[0].created_at.timestamp(),
                    item[0].id,
                )
            )
            total = len(entries)
            page = entries[offset : offset + limit]
            committee_ids = {committee.id for committee, _ in page}
            attempt_ids = {committee.attempt_id for committee, _ in page}
            call_ids = {committee.call_id for committee, _ in page}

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
            calls = {
                call.id: call
                for call in session.scalars(
                    select(DefenceCall).where(DefenceCall.id.in_(call_ids))
                ).all()
            }
            student_ids = {attempt.student_id for attempt in attempts.values()}
            students = {
                student.id: student
                for student in session.scalars(
                    select(Student).where(Student.id.in_(student_ids))
                ).all()
            }
            members_by_committee: dict[str, list[CommitteeMember]] = {}
            for member_row in session.scalars(
                select(CommitteeMember)
                .where(CommitteeMember.committee_id.in_(committee_ids))
                .order_by(CommitteeMember.committee_id, CommitteeMember.role)
            ).all():
                members_by_committee.setdefault(member_row.committee_id, []).append(member_row)
            for committee_members in members_by_committee.values():
                committee_members.sort(key=lambda row: COMMITTEE_ROLES.index(row.role))
            member_teacher_ids = {
                member_row.teacher_id
                for committee_members in members_by_committee.values()
                for member_row in committee_members
            }
            member_teachers = people_repository.teachers_by_ids(
                session,
                sorted(member_teacher_ids),
            )

            confirmed: dict[str, DefenceAppointment] = {}
            for appointment in session.scalars(
                select(DefenceAppointment)
                .where(
                    DefenceAppointment.attempt_id.in_(attempt_ids),
                    DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
                )
                .order_by(
                    DefenceAppointment.created_at,
                    DefenceAppointment.id,
                )
            ).all():
                confirmed[appointment.attempt_id] = appointment

            slot_ids = {appointment.slot_id for appointment in confirmed.values()}
            slots = {
                slot.id: slot
                for slot in session.scalars(
                    select(DefenceSlot).where(DefenceSlot.id.in_(slot_ids))
                ).all()
            }
            room_ids = {appointment_row.room_id for appointment_row in confirmed.values()}
            rooms = {
                room.id: room
                for room in session.scalars(select(Room).where(Room.id.in_(room_ids))).all()
            }

            issue_by_attempt: dict[str, CommitteeIssue] = {}
            latest_replacement: dict[str, CommitteeReplacement] = {}
            if teacher is not None:
                for stored_issue, attempt_id in session.execute(
                    select(CommitteeIssue, Committee.attempt_id)
                    .join(Committee, Committee.id == CommitteeIssue.committee_id)
                    .where(
                        Committee.attempt_id.in_(attempt_ids),
                        CommitteeIssue.teacher_id == teacher.id,
                    )
                    .order_by(
                        CommitteeIssue.created_at,
                        CommitteeIssue.id,
                    )
                ).all():
                    issue_by_attempt[attempt_id] = stored_issue
                for stored_replacement in session.scalars(
                    select(CommitteeReplacement)
                    .where(
                        or_(
                            CommitteeReplacement.old_committee_id.in_(committee_ids),
                            CommitteeReplacement.new_committee_id.in_(committee_ids),
                        )
                    )
                    .order_by(
                        CommitteeReplacement.created_at,
                        CommitteeReplacement.id,
                    )
                ).all():
                    if stored_replacement.old_committee_id in committee_ids:
                        latest_replacement[stored_replacement.old_committee_id] = stored_replacement
                    if stored_replacement.new_committee_id in committee_ids:
                        latest_replacement[stored_replacement.new_committee_id] = stored_replacement

            now = utc_now()
            today = datetime.now(ZoneInfo(self.timezone)).date()
            items: list[MyCommitteeRead] = []
            for committee, member in page:
                attempt = attempts.get(committee.attempt_id)
                thesis = theses.get(attempt.thesis_id) if attempt else None
                student = students.get(attempt.student_id) if attempt else None
                call = calls.get(committee.call_id)
                appointment_row = confirmed.get(committee.attempt_id)
                if appointment_row is not None and appointment_row.committee_id != committee.id:
                    appointment_row = None
                appointment_read = None
                if appointment_row is not None:
                    slot = slots.get(appointment_row.slot_id)
                    room = rooms.get(appointment_row.room_id)
                    if slot is not None and room is not None:
                        appointment_read = MyCommitteeAppointmentRead(
                            id=appointment_row.id,
                            state=DefenceAppointmentState(appointment_row.state),
                            slot_id=slot.id,
                            slot_date=slot.slot_date,
                            start_time=slot.start_time,
                            end_time=slot.end_time,
                            room_id=room.id,
                            room_code=room.code,
                            room_name=room.name,
                        )
                issue_row = issue_by_attempt.get(committee.attempt_id)
                replacement_row = latest_replacement.get(committee.id)
                current_teacher_id = member.teacher_id if member is not None else None
                committee_members = members_by_committee.get(committee.id, [])
                other_members = [
                    MyCommitteeOtherMemberRead(
                        teacher_id=row.teacher_id,
                        role=CommitteeMemberRole(row.role),
                        short_name=(
                            member_teachers[row.teacher_id].person.short_name
                            if row.teacher_id in member_teachers
                            else row.teacher_id
                        ),
                        full_name=(
                            member_teachers[row.teacher_id].person.display_name
                            if row.teacher_id in member_teachers
                            else row.teacher_id
                        ),
                    )
                    for row in committee_members
                    if row.teacher_id != current_teacher_id
                ]
                cutoff_date = _issue_cutoff_date(call) if call is not None else None
                appointment_slot = (
                    slots.get(appointment_row.slot_id) if appointment_row is not None else None
                )
                items.append(
                    MyCommitteeRead(
                        committee_id=committee.id,
                        call_id=committee.call_id,
                        term_id=committee.term_id,
                        attempt_id=committee.attempt_id,
                        thesis_id=thesis.id if thesis is not None else "",
                        thesis_title=thesis.title if thesis is not None else "",
                        modality=(ThesisModality(thesis.modality) if thesis is not None else None),
                        student_id=student.id if student is not None else "",
                        student_name=(student.person.short_name if student is not None else ""),
                        student_full_name=(
                            student.person.display_name if student is not None else ""
                        ),
                        call_name=call.name if call is not None else "",
                        role=(CommitteeMemberRole(member.role) if member is not None else None),
                        member_id=member.id if member is not None else None,
                        committee_status=CommitteeStatus(committee.status),
                        member_count=len(committee_members),
                        other_members=other_members,
                        is_past=(
                            appointment_slot is not None and appointment_slot.slot_date < today
                        ),
                        appointment=appointment_read,
                        issue=(
                            MyCommitteeIssueRead(
                                id=issue_row.id,
                                status=CommitteeIssueStatus(issue_row.status),
                                reason=issue_row.reason,
                                decision_reason=issue_row.decision_reason,
                                created_at=issue_row.created_at,
                            )
                            if issue_row is not None
                            else None
                        ),
                        replacement=(
                            MyCommitteeReplacementRead(
                                id=replacement_row.id,
                                status=CommitteeReplacementStatus(replacement_row.status),
                                mode=CommitteeReplacementMode(replacement_row.mode),
                                scope=CommitteeReplacementScope(replacement_row.scope),
                                old_committee_id=replacement_row.old_committee_id,
                                new_committee_id=replacement_row.new_committee_id,
                                old_appointment_id=(replacement_row.old_appointment_id),
                                new_appointment_id=(replacement_row.new_appointment_id),
                                created_at=replacement_row.created_at,
                                completed_at=replacement_row.completed_at,
                            )
                            if replacement_row is not None
                            else None
                        ),
                        issue_cutoff_weeks=(call.issue_cutoff_weeks if call is not None else 0),
                        issue_cutoff_date=cutoff_date
                        if cutoff_date is not None
                        else committee.created_at.date(),
                        issue_window_open=(
                            call is not None and now < _issue_cutoff_instant(call, self.timezone)
                        ),
                        version=committee.version,
                        created_at=committee.created_at,
                        updated_at=committee.updated_at,
                    )
                )
            return MyCommitteeList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    def list_issues(
        self,
        actor: Actor,
        *,
        status: CommitteeIssueStatus | None,
        unresolved: bool,
        committee_id: str | None,
        limit: int,
        offset: int,
    ) -> CommitteeIssueList:
        self._require(actor, Permission.COMMITTEE_ISSUE_DECIDE)
        with self.database.read_session() as session:
            items, total = repository.list_issues(
                session,
                status=status.value if status is not None else None,
                unresolved=unresolved,
                committee_id=committee_id,
                limit=limit,
                offset=offset,
            )
            issue_ids = {item.id for item in items}
            replacements_by_issue: dict[str, CommitteeReplacement] = {}
            if issue_ids:
                for replacement in session.scalars(
                    select(CommitteeReplacement)
                    .where(CommitteeReplacement.issue_id.in_(issue_ids))
                    .order_by(
                        CommitteeReplacement.created_at,
                        CommitteeReplacement.id,
                    )
                ).all():
                    if replacement.issue_id is not None:
                        replacements_by_issue[replacement.issue_id] = replacement
            committee_ids = {item.committee_id for item in items}
            committees = {
                committee.id: committee
                for committee in session.scalars(
                    select(Committee).where(Committee.id.in_(committee_ids))
                ).all()
            }
            attempt_ids = {committee.attempt_id for committee in committees.values()}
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
            call_ids = {committee.call_id for committee in committees.values()}
            calls = {
                call.id: call
                for call in session.scalars(
                    select(DefenceCall).where(DefenceCall.id.in_(call_ids))
                ).all()
            }
            teacher_ids = {item.teacher_id for item in items}
            teachers = {
                teacher.id: teacher
                for teacher in session.scalars(
                    select(Teacher).where(Teacher.id.in_(teacher_ids))
                ).all()
            }
            persons = {
                person.id: person
                for person in session.scalars(
                    select(Person).where(
                        Person.id.in_({teacher.person_id for teacher in teachers.values()})
                    )
                ).all()
            }
            member_ids = {
                item.committee_member_id for item in items if item.committee_member_id is not None
            }
            members = {
                member.id: member
                for member in session.scalars(
                    select(CommitteeMember).where(CommitteeMember.id.in_(member_ids))
                ).all()
            }

            def context_for(committee_id_value: str) -> tuple[str, str]:
                committee = committees.get(committee_id_value)
                if committee is None:
                    return "", ""
                attempt = attempts.get(committee.attempt_id)
                thesis = theses.get(attempt.thesis_id) if attempt else None
                call = calls.get(committee.call_id)
                return (
                    thesis.title if thesis is not None else "",
                    call.name if call is not None else "",
                )

            def thesis_id_for(committee_id_value: str) -> str:
                committee = committees.get(committee_id_value)
                if committee is None:
                    return ""
                attempt = attempts.get(committee.attempt_id)
                return attempt.thesis_id if attempt is not None else ""

            def teacher_name(teacher_id_value: str) -> str:
                teacher = teachers.get(teacher_id_value)
                person = persons.get(teacher.person_id) if teacher else None
                return person.display_name if person is not None else ""

            return CommitteeIssueList(
                items=[
                    CommitteeIssueSummaryRead(
                        id=item.id,
                        committee_id=item.committee_id,
                        thesis_id=thesis_id_for(item.committee_id),
                        thesis_title=context_for(item.committee_id)[0],
                        call_name=context_for(item.committee_id)[1],
                        committee_member_id=item.committee_member_id,
                        teacher_id=item.teacher_id,
                        teacher_name=teacher_name(item.teacher_id),
                        member_role=(
                            CommitteeMemberRole(members[item.committee_member_id].role)
                            if item.committee_member_id in members
                            else None
                        ),
                        reason=item.reason,
                        status=CommitteeIssueStatus(item.status),
                        decided_by_user_id=item.decided_by_user_id,
                        decided_at=item.decided_at,
                        decision_reason=item.decision_reason,
                        replacement_id=(
                            replacements_by_issue[item.id].id
                            if item.id in replacements_by_issue
                            else None
                        ),
                        replacement_status=(
                            CommitteeReplacementStatus(replacements_by_issue[item.id].status)
                            if item.id in replacements_by_issue
                            else None
                        ),
                        replacement_mode=(
                            CommitteeReplacementMode(replacements_by_issue[item.id].mode)
                            if item.id in replacements_by_issue
                            else None
                        ),
                        version=item.version,
                        created_at=item.created_at,
                        updated_at=item.updated_at,
                    )
                    for item in items
                ],
                total=total,
                limit=limit,
                offset=offset,
            )

    def list_replacements(
        self,
        actor: Actor,
        *,
        status: CommitteeReplacementStatus | None,
        committee_id: str | None,
        mode: CommitteeReplacementMode | None,
        limit: int,
        offset: int,
    ) -> CommitteeReplacementList:
        self._require(actor, Permission.COMMITTEE_REPLACE)
        with self.database.read_session() as session:
            items, total = repository.list_replacements(
                session,
                status=status.value if status is not None else None,
                committee_id=committee_id,
                mode=mode.value if mode is not None else None,
                limit=limit,
                offset=offset,
            )
            committee_ids = {
                value
                for item in items
                for value in (item.old_committee_id, item.new_committee_id)
                if value is not None
            }
            committees = {
                committee.id: committee
                for committee in session.scalars(
                    select(Committee).where(Committee.id.in_(committee_ids))
                ).all()
            }
            attempt_ids = {committee.attempt_id for committee in committees.values()}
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
            call_ids = {committee.call_id for committee in committees.values()}
            calls = {
                call.id: call
                for call in session.scalars(
                    select(DefenceCall).where(DefenceCall.id.in_(call_ids))
                ).all()
            }
            member_ids = {
                item.replaced_committee_member_id
                for item in items
                if item.replaced_committee_member_id is not None
            }
            members = {
                member.id: member
                for member in session.scalars(
                    select(CommitteeMember).where(CommitteeMember.id.in_(member_ids))
                ).all()
            }
            teacher_ids = {member.teacher_id for member in members.values()} | {
                item.requested_teacher_id for item in items if item.requested_teacher_id is not None
            }
            teachers = {
                teacher.id: teacher
                for teacher in session.scalars(
                    select(Teacher).where(Teacher.id.in_(teacher_ids))
                ).all()
            }
            persons = {
                person.id: person
                for person in session.scalars(
                    select(Person).where(
                        Person.id.in_({teacher.person_id for teacher in teachers.values()})
                    )
                ).all()
            }

            def context_for(committee_id_value: str) -> tuple[str, str]:
                committee = committees.get(committee_id_value)
                if committee is None:
                    return "", ""
                attempt = attempts.get(committee.attempt_id)
                thesis = theses.get(attempt.thesis_id) if attempt else None
                call = calls.get(committee.call_id)
                return (
                    thesis.title if thesis is not None else "",
                    call.name if call is not None else "",
                )

            def thesis_id_for(committee_id_value: str) -> str:
                committee = committees.get(committee_id_value)
                if committee is None:
                    return ""
                attempt = attempts.get(committee.attempt_id)
                return attempt.thesis_id if attempt is not None else ""

            def member_teacher_name(member_id_value: str | None) -> str:
                member = members.get(member_id_value or "")
                teacher = teachers.get(member.teacher_id) if member else None
                person = persons.get(teacher.person_id) if teacher else None
                return person.display_name if person is not None else ""

            def requested_teacher_name(teacher_id_value: str | None) -> str | None:
                teacher = teachers.get(teacher_id_value or "")
                person = persons.get(teacher.person_id) if teacher else None
                return person.display_name if person is not None else None

            return CommitteeReplacementList(
                items=[
                    CommitteeReplacementSummaryRead(
                        id=item.id,
                        issue_id=item.issue_id,
                        old_committee_id=item.old_committee_id,
                        thesis_id=thesis_id_for(item.old_committee_id),
                        thesis_title=context_for(item.old_committee_id)[0],
                        call_name=context_for(item.old_committee_id)[1],
                        replaced_teacher_name=member_teacher_name(
                            item.replaced_committee_member_id
                        ),
                        replaced_member_role=(
                            CommitteeMemberRole(members[item.replaced_committee_member_id].role)
                            if item.replaced_committee_member_id in members
                            else None
                        ),
                        new_committee_id=item.new_committee_id,
                        old_appointment_id=item.old_appointment_id,
                        new_appointment_id=item.new_appointment_id,
                        run_id=item.run_id,
                        mode=CommitteeReplacementMode(item.mode),
                        scope=CommitteeReplacementScope(item.scope),
                        replaced_committee_member_id=item.replaced_committee_member_id,
                        requested_teacher_id=item.requested_teacher_id,
                        requested_teacher_name=requested_teacher_name(item.requested_teacher_id),
                        status=CommitteeReplacementStatus(item.status),
                        reason=item.reason,
                        decision_reason=item.decision_reason,
                        requested_by_user_id=item.requested_by_user_id,
                        completed_by_user_id=item.completed_by_user_id,
                        completed_at=item.completed_at,
                        diagnostic_count=len(json.loads(item.diagnostics_json)),
                        version=item.version,
                        created_at=item.created_at,
                        updated_at=item.updated_at,
                    )
                    for item in items
                ],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_service_projection(self, term_id: str) -> list[TeacherServiceSnapshot]:
        """Return the interim measure for every active teacher in the window."""

        with self.database.read_session() as session:
            return self._service_projection(session, term_id)

    def _service_projection(
        self,
        session: Session,
        term_id: str,
    ) -> list[TeacherServiceSnapshot]:
        term = repository.get_term(session, term_id)
        if term is None:
            raise _not_found("The term does not exist.")
        year = repository.get_academic_year(session, term.academic_year_id)
        if year is None:
            raise _not_found("The academic year does not exist.")
        previous = repository.get_previous_academic_year(
            session,
            starts_on=year.starts_on,
        )
        year_ids = {year.id}
        if previous is not None:
            year_ids.add(previous.id)
        terms = repository.list_terms_for_years(session, year_ids)
        term_ids = {row.id for row in terms}
        calls = repository.list_calls_for_terms(session, term_ids)
        teachers = repository.list_active_teachers(session)
        teacher_ids = {teacher.id for teacher in teachers}
        exclusions = repository.list_active_exclusions(
            session,
            teacher_ids=teacher_ids,
            term_ids=term_ids,
        )
        service_rows = repository.list_active_service_rows(
            session,
            year_ids=year_ids,
        )

        counts: dict[str, int] = dict.fromkeys(teacher_ids, 0)
        committee_ids: dict[str, set[str]] = {teacher_id: set() for teacher_id in teacher_ids}
        last_served: dict[str, datetime | None] = dict.fromkeys(teacher_ids)
        for member, committee, _attempt, row_term, call in service_rows:
            if member.teacher_id not in counts:
                continue
            counts[member.teacher_id] += 1
            committee_ids[member.teacher_id].add(committee.id)
            served_at = call.enrolment_opens_at or datetime.combine(
                row_term.starts_on,
                time.min,
                tzinfo=UTC,
            )
            current = last_served[member.teacher_id]
            if current is None or served_at > current:
                last_served[member.teacher_id] = served_at

        by_teacher_term: dict[tuple[str, str], list[TeacherAvailabilityExclusion]] = {}
        for exclusion in exclusions:
            by_teacher_term.setdefault(
                (exclusion.teacher_id, exclusion.term_id),
                [],
            ).append(exclusion)

        snapshots: list[TeacherServiceSnapshot] = []
        for teacher in teachers:
            capacity = Decimal("0")
            for call in calls:
                factors = [Decimal("1")]
                for exclusion in by_teacher_term.get(
                    (teacher.id, call.term_id),
                    [],
                ):
                    if exclusion.defence_call_id in (None, call.id):
                        factors.append(exclusion.capacity_factor)
                capacity += min(factors)
            service_count = counts[teacher.id]
            weighted = Decimal(service_count) / capacity if capacity > 0 else None
            snapshots.append(
                TeacherServiceSnapshot(
                    teacher_id=teacher.id,
                    service_count=service_count,
                    capacity_units=capacity,
                    weighted_load=weighted,
                    last_served_at=last_served[teacher.id],
                    committee_ids=tuple(sorted(committee_ids[teacher.id])),
                )
            )
        return snapshots

    def build_plan_request(self, attempt_id: str) -> CommitteePlanRequest:
        """Load one attempt into a pure planner request."""

        with self.database.read_session() as session:
            attempt = repository.get_attempt(session, attempt_id)
            if attempt is None:
                raise _not_found("The enrolment attempt does not exist.")
            term = repository.get_term(session, attempt.term_id)
            if term is None:
                raise _not_found("The term does not exist.")
            call = session.get(DefenceCall, attempt.call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            planner_context = self._planner_context(session, term, call)
            target = self._target_for_attempts(session, [attempt], call, term)[attempt.id]
            return CommitteePlanRequest(
                policy_version=COMMITTEE_POLICY_VERSION,
                targets=(target,),
                teachers=planner_context.teachers,
            )

    def plan_attempt(self, attempt_id: str) -> CommitteePlanResult:
        """Plan one attempt without persisting a run or committee."""

        return self.planner.plan(self.build_plan_request(attempt_id))

    def create_run(
        self,
        actor: Actor,
        call_id: str,
        payload: CommitteeRunCreate,
        context: RequestContext,
    ) -> CommitteeRunRead:
        """Execute one call-scoped or single-attempt committee run.

        Everything the run produces commits in one transaction: the run row,
        committees, members, diagnostics, the reconciliation task, and audit.
        An unexpected failure rolls the whole transaction back, as the contract
        requires; the endpoint then reports an unexpected error.
        """

        self._require(actor, Permission.COMMITTEE_RUN)
        with self.database.write_session() as session:
            call = session.get(DefenceCall, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            term = repository.get_term(session, call.term_id)
            if term is None:
                raise _not_found("The term does not exist.")

            targets_attempts = self._select_targets(session, call, payload)
            planner_context = self._planner_context(session, term, call)
            target_by_attempt = self._target_for_attempts(session, targets_attempts, call, term)

            started_at = utc_now()
            run = CommitteeRun(
                call_id=call.id,
                term_id=term.id,
                scope=payload.scope.value,
                trigger=payload.trigger.value,
                status=CommitteeRunStatus.RUNNING.value,
                policy_version=COMMITTEE_POLICY_VERSION,
                parameters_json=json.dumps(
                    self._parameters(payload),
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                service_snapshot_json=json.dumps(
                    self._service_snapshot(planner_context),
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                availability_snapshot_json=json.dumps(
                    self._availability_snapshot(planner_context),
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                diagnostics_json="[]",
                requested_by_user_id=actor.user_id,
                started_at=started_at,
            )
            session.add(run)
            session.flush()
            record_audit(
                session,
                action="committee.run.requested",
                entity_type="committee_run",
                entity_id=run.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "call_id": call.id,
                    "term_id": term.id,
                    "scope": run.scope,
                    "trigger": run.trigger,
                    "target_count": len(targets_attempts),
                    "policy_version": run.policy_version,
                },
            )

            diagnostics: list[CommitteePlanDiagnostic] = []
            planned_targets: list[CommitteeTarget] = []
            for attempt in targets_attempts:
                target = target_by_attempt[attempt.id]
                if self._is_additional_target(attempt, call):
                    reused = self._try_reuse(
                        session,
                        run=run,
                        target=target,
                        thesis_id=attempt.thesis_id,
                        term_id=term.id,
                        planner_context=planner_context,
                    )
                    if reused is not None:
                        diagnostics.extend(reused)
                        continue
                planned_targets.append(target)

            result = self.planner.plan(
                CommitteePlanRequest(
                    policy_version=COMMITTEE_POLICY_VERSION,
                    targets=tuple(planned_targets),
                    teachers=planner_context.teachers,
                )
            )
            attempt_by_id = {attempt.id: attempt for attempt in targets_attempts}
            for assignment in result.assignments:
                self._write_committee(
                    session,
                    run=run,
                    target=target_by_attempt[assignment.attempt_id],
                    members=assignment.members,
                    reused_from_committee_id=None,
                    actor=actor,
                    context=context,
                )
            diagnostics.extend(result.diagnostics)

            assigned = len(repository.list_committees_for_run(session, run.id))
            status = CommitteeRunStatus.PARTIAL if diagnostics else CommitteeRunStatus.COMPLETED
            run.status = status.value
            run.diagnostics_json = json.dumps(
                [
                    {
                        "code": diagnostic.code,
                        "attempt_id": diagnostic.attempt_id,
                        "thesis_id": diagnostic.thesis_id,
                        "message": diagnostic.message,
                        "blocking_rules": list(diagnostic.blocking_rules),
                    }
                    for diagnostic in diagnostics
                ],
                ensure_ascii=False,
                sort_keys=True,
            )
            run.completed_at = utc_now()

            if diagnostics:
                self._create_reconciliation_task(
                    session,
                    run=run,
                    diagnostics=diagnostics,
                    attempt_by_id=attempt_by_id,
                    calls={call.id: call},
                    term=term,
                    actor=actor,
                    context=context,
                )

            record_audit(
                session,
                action="committee.run.completed",
                entity_type="committee_run",
                entity_id=run.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "status": run.status,
                    "target_count": len(targets_attempts),
                    "assigned_count": assigned,
                    "diagnostic_count": len(diagnostics),
                },
            )
            session.flush()
            return self._run_read(session, run)

    def _select_targets(
        self,
        session: Session,
        call: DefenceCall,
        payload: CommitteeRunCreate,
    ) -> list[ThesisAttempt]:
        scope = payload.scope
        trigger = payload.trigger
        if scope is CommitteeRunScope.CALL:
            if trigger is not CommitteeRunTrigger.MAIN or payload.attempt_id is not None:
                raise _problem(
                    422,
                    ErrorCode.COMMITTEE_TRIGGER_INVALID,
                    "A call-scoped run requires the MAIN trigger and no attempt.",
                )
            attempts = repository.list_attempts_for_call(session, call.id)
            taken = repository.active_committee_ids_for_attempts(
                session,
                [attempt.id for attempt in attempts],
            )
            return [attempt for attempt in attempts if attempt.id not in taken]

        if payload.attempt_id is None or trigger is CommitteeRunTrigger.MAIN:
            raise _problem(
                422,
                ErrorCode.COMMITTEE_TRIGGER_INVALID,
                "A single-attempt run requires an attempt and a late or additional trigger.",
            )
        attempt = repository.get_attempt(session, payload.attempt_id)
        if attempt is None or attempt.call_id != call.id:
            raise _not_found("The enrolment attempt does not exist in this call.")
        if attempt.status not in ACTIVE_ATTEMPT_STATUSES:
            raise _problem(
                422,
                ErrorCode.COMMITTEE_TRIGGER_INVALID,
                "The attempt is not active and cannot receive a committee.",
            )
        if repository.active_committee_for_attempt(session, attempt.id) is not None:
            raise _problem(
                409,
                ErrorCode.COMMITTEE_ALREADY_ASSIGNED,
                "The attempt already has an active committee.",
            )
        if trigger is CommitteeRunTrigger.LATE_ENROLMENT:
            if (
                call.kind != DefenceCallKind.ORDINARY.value
                or attempt.enrolment_source != ThesisAttemptEnrolmentSource.LATE_ORDINARY.value
            ):
                raise _problem(
                    422,
                    ErrorCode.COMMITTEE_TRIGGER_INVALID,
                    "A late-enrolment run requires a late ordinary attempt.",
                )
        elif not self._is_additional_target(attempt, call):
            raise _problem(
                422,
                ErrorCode.COMMITTEE_TRIGGER_INVALID,
                "An additional-call run requires an additional-call attempt.",
            )
        return [attempt]

    @staticmethod
    def _is_additional_target(attempt: ThesisAttempt, call: DefenceCall) -> bool:
        return (
            attempt.enrolment_source == ThesisAttemptEnrolmentSource.ADDITIONAL.value
            or call.kind == DefenceCallKind.ADDITIONAL.value
        )

    def _try_reuse(
        self,
        session: Session,
        *,
        run: CommitteeRun,
        target: CommitteeTarget,
        thesis_id: str,
        term_id: str,
        planner_context: _PlannerContext,
    ) -> list[CommitteePlanDiagnostic] | None:
        """Copy an ordinary-call committee when every member is still eligible.

        Returns diagnostics when a source committee exists but fails
        revalidation, and ``None`` when there is no source committee to reuse so
        the target falls through to the planner.
        """

        source = repository.active_ordinary_committee_for_thesis(
            session,
            thesis_id=thesis_id,
            term_id=term_id,
        )
        if source is None:
            return None
        source_members = repository.list_members(session, source.id)
        violations: dict[str, list[str]] = {}
        planned: list[PlannedMember] = []
        for source_member in source_members:
            teacher = planner_context.by_id.get(source_member.teacher_id)
            if teacher is None:
                violations[source_member.teacher_id] = ["NOT_ACTIVE"]
                continue
            role = CommitteeMemberRole(source_member.role)
            failed = list(member_rule_violations(target, teacher, role))
            if failed:
                violations[source_member.teacher_id] = failed
                continue
            planned.append(plan_member(target, teacher, role))

        presidents = [member for member in planned if member.role is CommitteeMemberRole.PRESIDENT]
        first_vocals = [
            member for member in planned if member.role is CommitteeMemberRole.FIRST_VOCAL
        ]
        if not violations and presidents and first_vocals:
            covered = set(presidents[0].area_ids) | set(first_vocals[0].area_ids)
            if target.main_area_id not in covered:
                violations[presidents[0].teacher_id] = ["MAIN_AREA_COVERAGE"]

        if violations:
            details = ", ".join(
                f"{teacher_id}: {'/'.join(rules)}"
                for teacher_id, rules in sorted(violations.items())
            )
            diagnostic = CommitteePlanDiagnostic(
                code="COMMITTEE_REUSE_REJECTED",
                attempt_id=target.attempt_id,
                thesis_id=target.thesis_id,
                message=(
                    "The ordinary-call committee can no longer be reused because a member "
                    f"failed revalidation ({details})."
                ),
                blocking_rules=tuple(
                    sorted({rule for rules in violations.values() for rule in rules})
                ),
            )
            record_audit(
                session,
                action="committee.reuse.rejected",
                entity_type="committee",
                entity_id=source.id,
                actor_user_id=run.requested_by_user_id,
                after={
                    "run_id": run.id,
                    "attempt_id": target.attempt_id,
                    "blocking_rules": list(diagnostic.blocking_rules),
                },
            )
            return [diagnostic]

        if len(planned) != len(COMMITTEE_ROLES):
            return [
                CommitteePlanDiagnostic(
                    code="COMMITTEE_REUSE_REJECTED",
                    attempt_id=target.attempt_id,
                    thesis_id=target.thesis_id,
                    message="The ordinary-call committee is incomplete and cannot be reused.",
                    blocking_rules=("INCOMPLETE_COMMITTEE",),
                )
            ]

        self._write_committee(
            session,
            run=run,
            target=target,
            members=tuple(planned),
            reused_from_committee_id=source.id,
            actor=None,
            context=None,
            audit_action="committee.reuse.accepted",
        )
        return []

    def _write_committee(
        self,
        session: Session,
        *,
        run: CommitteeRun,
        target: CommitteeTarget,
        members: tuple[PlannedMember, ...],
        reused_from_committee_id: str | None,
        actor: Actor | None,
        context: RequestContext | None,
        audit_action: str = "committee.created",
        sync_dossier: bool = True,
    ) -> Committee:
        committee = Committee(
            run_id=run.id,
            attempt_id=target.attempt_id,
            term_id=target.term_id,
            call_id=target.call_id,
            status=CommitteeStatus.ACTIVE.value,
            policy_version=run.policy_version,
            reused_from_committee_id=reused_from_committee_id,
        )
        session.add(committee)
        session.flush()
        for member in members:
            session.add(
                CommitteeMember(
                    committee_id=committee.id,
                    teacher_id=member.teacher_id,
                    role=member.role.value,
                    full_time_snapshot=member.full_time_snapshot,
                    area_ids_snapshot=json.dumps(list(member.area_ids)),
                    degree_ids_snapshot=json.dumps(list(member.degree_ids)),
                    service_count_snapshot=member.service_count,
                    weighted_load_snapshot=member.weighted_load.quantize(_LOAD_QUANTUM),
                    rule_trace_json=json.dumps(
                        member.rule_trace, ensure_ascii=False, sort_keys=True
                    ),
                )
            )
        record_audit(
            session,
            action=audit_action,
            entity_type="committee",
            entity_id=committee.id,
            actor_user_id=actor.user_id if actor is not None else run.requested_by_user_id,
            request_id=context.request_id if context is not None else None,
            ip_address=context.ip_address if context is not None else None,
            after={
                "run_id": run.id,
                "attempt_id": target.attempt_id,
                "roles": [member.role.value for member in members],
                "reused_from_committee_id": reused_from_committee_id,
            },
        )
        session.flush()
        if sync_dossier:
            sync_committee_activation_dossier(
                session,
                attempt_id=target.attempt_id,
                committee=committee,
                actor_user_id=(actor.user_id if actor is not None else run.requested_by_user_id),
                at=utc_now(),
                request_id=context.request_id if context is not None else None,
                ip_address=context.ip_address if context is not None else None,
                timezone=self.timezone,
            )
        return committee

    def _create_reconciliation_task(
        self,
        session: Session,
        *,
        run: CommitteeRun,
        diagnostics: list[CommitteePlanDiagnostic],
        attempt_by_id: dict[str, ThesisAttempt],
        calls: dict[str, DefenceCall],
        term: Term,
        actor: Actor,
        context: RequestContext,
    ) -> None:
        dedupe_key = f"committee-run:{run.id}"
        task = RegistrarTask(
            task_type=RegistrarTaskType.RECONCILIATION.value,
            status=RegistrarTaskStatus.PENDING.value,
            dedupe_key=dedupe_key,
            notes="Committee run needs clerk reconciliation.",
        )
        session.add(task)
        session.flush()
        for diagnostic in diagnostics:
            attempt = attempt_by_id.get(diagnostic.attempt_id or "")
            call = calls.get(attempt.call_id) if attempt is not None else None
            create_task_item_in_transaction(
                session,
                task,
                item_type=RegistrarTaskItemType.RECONCILIATION,
                external_reference=f"committee-run:{run.id}:attempt:{diagnostic.attempt_id}",
                thesis_id=diagnostic.thesis_id,
                student_id=attempt.student_id if attempt is not None else None,
                term_id=term.id,
                call_id=call.id if call is not None else None,
                error_code=diagnostic.code,
                error_message=diagnostic.message,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
        record_audit(
            session,
            action="committee.diagnostics.created",
            entity_type="committee_run",
            entity_id=run.id,
            actor_user_id=actor.user_id,
            request_id=context.request_id,
            ip_address=context.ip_address,
            after={"task_id": task.id, "diagnostic_count": len(diagnostics)},
        )

    @staticmethod
    def _parameters(payload: CommitteeRunCreate) -> dict[str, Any]:
        return {
            "policy_version": COMMITTEE_POLICY_VERSION,
            "fairness_window_years": COMMITTEE_FAIRNESS_WINDOW_YEARS,
            "roles": [role.value for role in COMMITTEE_ROLES],
            "objective": [
                "MINIMIZE_MAX_WEIGHTED_LOAD",
                "MINIMIZE_WEIGHTED_LOAD_VARIANCE",
                "PREFER_OLDER_LAST_SERVED_AT",
                "ASCENDING_TEACHER_ID",
            ],
            "service_measure": "CURRENT_EFFECTIVE_COMMITTEE_OBLIGATIONS",
            "capacity_rule": "SUM_OF_CALL_FACTORS_OVER_FAIRNESS_WINDOW",
            "scope": payload.scope.value,
            "trigger": payload.trigger.value,
        }

    @staticmethod
    def _service_snapshot(planner_context: _PlannerContext) -> list[dict[str, Any]]:
        return [
            {
                "teacher_id": snapshot.teacher_id,
                "service_count": snapshot.service_count,
                "capacity_units": str(snapshot.capacity_units),
                "weighted_load": (
                    str(snapshot.weighted_load) if snapshot.weighted_load is not None else None
                ),
                "last_served_at": (
                    snapshot.last_served_at.isoformat()
                    if snapshot.last_served_at is not None
                    else None
                ),
                "committee_ids": list(snapshot.committee_ids),
            }
            for snapshot in planner_context.service.values()
        ]

    @staticmethod
    def _availability_snapshot(planner_context: _PlannerContext) -> dict[str, Any]:
        exclusions = [
            {
                "exclusion_id": exclusion.id,
                "teacher_id": exclusion.teacher_id,
                "term_id": exclusion.term_id,
                "call_id": exclusion.defence_call_id,
                "scope": "CALL" if exclusion.defence_call_id is not None else "TERM",
                "reason_category": exclusion.reason_category,
                "capacity_factor": str(exclusion.capacity_factor),
            }
            for exclusion in planner_context.exclusions
        ]
        return {
            "exclusions": exclusions,
            "call_factors": {
                teacher_id: str(factor)
                for teacher_id, factor in sorted(planner_context.call_factors.items())
            },
        }

    def _planner_context(
        self,
        session: Session,
        term: Term,
        call: DefenceCall,
    ) -> _PlannerContext:
        teachers = repository.list_active_teachers(session)
        teacher_ids = {teacher.id for teacher in teachers}
        areas = people_repository.area_ids_for_teachers(session, sorted(teacher_ids))
        degrees = people_repository.degree_ids_for_teachers(session, sorted(teacher_ids))
        service = {
            snapshot.teacher_id: snapshot for snapshot in self._service_projection(session, term.id)
        }
        exclusions = repository.list_active_exclusions(
            session,
            teacher_ids=teacher_ids,
            term_ids={term.id},
        )
        by_teacher: dict[str, list[TeacherAvailabilityExclusion]] = {}
        for exclusion in exclusions:
            by_teacher.setdefault(exclusion.teacher_id, []).append(exclusion)

        planner_teachers: list[PlannerTeacher] = []
        call_factors: dict[str, Decimal] = {}
        for teacher in teachers:
            snapshot = service.get(teacher.id)
            if snapshot is None:
                continue
            factors = [Decimal("1")]
            for exclusion in by_teacher.get(teacher.id, []):
                if exclusion.defence_call_id in (None, call.id):
                    factors.append(exclusion.capacity_factor)
            factor = min(factors)
            call_factors[teacher.id] = factor
            planner_teachers.append(
                PlannerTeacher(
                    teacher_id=teacher.id,
                    full_time=teacher.full_time,
                    area_ids=frozenset(areas.get(teacher.id, [])),
                    degree_ids=frozenset(degrees.get(teacher.id, [])),
                    availability_factor=factor,
                    service_count=snapshot.service_count,
                    capacity_units=snapshot.capacity_units,
                    last_served_at=snapshot.last_served_at,
                )
            )
        return _PlannerContext(
            teachers=tuple(planner_teachers),
            by_id={teacher.teacher_id: teacher for teacher in planner_teachers},
            service=service,
            exclusions=tuple(exclusions),
            call_factors=call_factors,
        )

    def _target_for_attempts(
        self,
        session: Session,
        attempts: list[ThesisAttempt],
        call: DefenceCall,
        term: Term,
    ) -> dict[str, CommitteeTarget]:
        """Load frozen target inputs for the requested attempts in batches."""

        if not attempts:
            return {}
        thesis_ids = {attempt.thesis_id for attempt in attempts}
        theses = {
            thesis.id: thesis
            for thesis in session.scalars(select(Thesis).where(Thesis.id.in_(thesis_ids))).all()
        }
        degree_rows: dict[str, list[ThesisDegree]] = {}
        for row in session.scalars(
            select(ThesisDegree)
            .where(ThesisDegree.thesis_id.in_(thesis_ids))
            .order_by(ThesisDegree.thesis_id, ThesisDegree.kind, ThesisDegree.degree_id)
        ).all():
            degree_rows.setdefault(row.thesis_id, []).append(row)
        supervisors: dict[str, set[str]] = {}
        for thesis_id, teacher_id in session.execute(
            select(ThesisSupervisor.thesis_id, ThesisSupervisor.teacher_id).where(
                ThesisSupervisor.thesis_id.in_(thesis_ids),
                ThesisSupervisor.teacher_id.is_not(None),
            )
        ).all():
            if teacher_id is not None:
                supervisors.setdefault(thesis_id, set()).add(teacher_id)
        degree_ids = {
            thesis.degree_id for thesis in theses.values() if thesis.degree_id is not None
        }
        degrees = {
            degree.id: degree
            for degree in session.scalars(select(Degree).where(Degree.id.in_(degree_ids))).all()
        }
        double_degree_ids = [
            degree.id for degree in degrees.values() if degree.kind == DegreeKind.DOUBLE.value
        ]
        base_degrees = reference_repository.base_degrees_for_double_degrees(
            session,
            double_degree_ids,
        )

        targets: dict[str, CommitteeTarget] = {}
        for attempt in attempts:
            thesis = theses.get(attempt.thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            rows = degree_rows.get(thesis.id, [])
            degree = degrees.get(thesis.degree_id)
            if degree is None:
                raise _not_found("The thesis degree does not exist.")
            primary = next(
                (row for row in rows if row.kind == ThesisDegreeKind.PRIMARY.value),
                None,
            )
            level = primary.level if primary is not None else degree.level
            accepted_degrees = {degree.id}
            accepted_degrees.update(base.id for base in base_degrees.get(degree.id, []))
            targets[attempt.id] = CommitteeTarget(
                attempt_id=attempt.id,
                thesis_id=thesis.id,
                term_id=term.id,
                call_id=call.id,
                degree_level=level,
                degree_ids=frozenset(accepted_degrees),
                area_ids=frozenset(
                    area_id
                    for area_id in (thesis.main_area_id, thesis.secondary_area_id)
                    if area_id is not None
                ),
                main_area_id=thesis.main_area_id,
                supervisor_teacher_ids=frozenset(supervisors.get(thesis.id, set())),
            )
        return targets
