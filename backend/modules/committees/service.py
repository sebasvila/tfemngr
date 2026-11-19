"""Committee read services and the interim service projection."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.committees import repository
from backend.modules.committees.models import Committee, CommitteeMember, CommitteeRun
from backend.modules.committees.planner import (
    CommitteePlanner,
    CommitteePlanRequest,
    CommitteePlanResult,
    CommitteeTarget,
    DeterministicBacktrackingPlanner,
    PlannerTeacher,
)
from backend.modules.committees.policy import COMMITTEE_POLICY_VERSION
from backend.modules.committees.schemas import (
    CommitteeDiagnosticRead,
    CommitteeMemberRead,
    CommitteeRead,
    CommitteeRunRead,
)
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.context import Actor
from backend.modules.identity.overview import overview_access
from backend.modules.identity.roles import Permission
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Teacher, TeacherAvailabilityExclusion
from backend.modules.reference.models import DefenceCall, Degree
from backend.modules.theses.models import Thesis, ThesisDegree, ThesisSupervisor
from backend.platform.db import Database
from backend.platform.problems import forbidden as _forbidden
from backend.platform.problems import not_found as _not_found
from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    CommitteeStatus,
)


@dataclass(frozen=True)
class TeacherServiceSnapshot:
    """The interim committee service measure for one teacher."""

    teacher_id: str
    service_count: int
    capacity_units: Decimal
    weighted_load: Decimal | None
    last_served_at: datetime | None
    committee_ids: tuple[str, ...]


def _json_list(value: str) -> list[str]:
    parsed = json.loads(value)
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


def _json_dict(value: str) -> dict[str, Any]:
    parsed = json.loads(value)
    return parsed if isinstance(parsed, dict) else {}


def _member_read(value: CommitteeMember) -> CommitteeMemberRead:
    return CommitteeMemberRead(
        id=value.id,
        committee_id=value.committee_id,
        teacher_id=value.teacher_id,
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
    ) -> None:
        self.database = database
        self.planner = planner or DeterministicBacktrackingPlanner()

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

    def _committee_read(self, session: Session, committee: Committee) -> CommitteeRead:
        attempt = repository.get_attempt(session, committee.attempt_id)
        if attempt is None:
            raise _not_found("The enrolment attempt does not exist.")
        thesis = self._thesis_for_attempt(session, attempt)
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
                _member_read(member) for member in repository.list_members(session, committee.id)
            ],
            version=committee.version,
            created_at=committee.created_at,
            updated_at=committee.updated_at,
        )

    def _run_read(self, session: Session, run: CommitteeRun) -> CommitteeRunRead:
        committees = [
            self._committee_read(session, committee)
            for committee in repository.list_committees_for_run(session, run.id)
        ]
        diagnostics = [
            CommitteeDiagnosticRead.model_validate(item)
            for item in json.loads(run.diagnostics_json)
        ]
        assigned_count = len(committees)
        reused_count = sum(
            1 for committee in committees if committee.reused_from_committee_id is not None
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
            target_count=assigned_count + len(diagnostics),
            assigned_count=assigned_count,
            reused_count=reused_count,
            diagnostic_count=len(diagnostics),
            diagnostics=diagnostics,
            committees=committees,
            requested_by_user_id=run.requested_by_user_id,
            started_at=run.started_at,
            completed_at=run.completed_at,
            version=run.version,
            created_at=run.created_at,
            updated_at=run.updated_at,
        )

    def get_run(self, actor: Actor, run_id: str) -> CommitteeRunRead:
        self._require(actor, Permission.COMMITTEE_READ)
        with self.database.read_session() as session:
            run = repository.get_run(session, run_id)
            if run is None:
                raise _not_found("The committee run does not exist.")
            access = overview_access(actor)
            if access is None:
                raise _forbidden("You cannot read this committee run.")
            if not access.all_records:
                for committee in repository.list_committees_for_run(session, run.id):
                    attempt = repository.get_attempt(session, committee.attempt_id)
                    if attempt is None:
                        raise _not_found("The enrolment attempt does not exist.")
                    thesis = self._thesis_for_attempt(session, attempt)
                    if thesis.degree_id not in access.degree_ids:
                        raise _forbidden("You cannot read this committee run.")
            return self._run_read(session, run)

    def get_committee(self, actor: Actor, committee_id: str) -> CommitteeRead:
        self._require(actor, Permission.COMMITTEE_READ)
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
            thesis = self._thesis_for_attempt(session, attempt)
            degree_rows = list(
                session.scalars(
                    select(ThesisDegree)
                    .where(ThesisDegree.thesis_id == thesis.id)
                    .order_by(ThesisDegree.kind, ThesisDegree.degree_id)
                ).all()
            )
            accepted_degrees = {row.degree_id for row in degree_rows}
            degree = session.get(Degree, thesis.degree_id)
            if degree is None:
                raise _not_found("The thesis degree does not exist.")
            level = degree_rows[0].level if degree_rows else degree.level
            supervisor_ids = {
                teacher_id
                for teacher_id in session.scalars(
                    select(ThesisSupervisor.teacher_id).where(
                        ThesisSupervisor.thesis_id == thesis.id,
                        ThesisSupervisor.teacher_id.is_not(None),
                    )
                ).all()
                if teacher_id is not None
            }
            teachers = repository.list_active_teachers(session)
            teacher_ids = {teacher.id for teacher in teachers}
            areas = people_repository.area_ids_for_teachers(
                session,
                sorted(teacher_ids),
            )
            degrees = people_repository.degree_ids_for_teachers(
                session,
                sorted(teacher_ids),
            )
            service = {
                snapshot.teacher_id: snapshot
                for snapshot in self._service_projection(session, term.id)
            }
            exclusions = repository.list_active_exclusions(
                session,
                teacher_ids=teacher_ids,
                term_ids={term.id},
            )
            exclusions_by_teacher: dict[str, list[TeacherAvailabilityExclusion]] = {}
            for exclusion in exclusions:
                exclusions_by_teacher.setdefault(exclusion.teacher_id, []).append(exclusion)

            planner_teachers: list[PlannerTeacher] = []
            for teacher in teachers:
                snapshot = service.get(teacher.id)
                if snapshot is None:
                    continue
                factors = [Decimal("1")]
                for exclusion in exclusions_by_teacher.get(teacher.id, []):
                    if exclusion.defence_call_id in (None, call.id):
                        factors.append(exclusion.capacity_factor)
                planner_teachers.append(
                    PlannerTeacher(
                        teacher_id=teacher.id,
                        full_time=teacher.full_time,
                        area_ids=frozenset(areas.get(teacher.id, [])),
                        degree_ids=frozenset(degrees.get(teacher.id, [])),
                        availability_factor=min(factors),
                        service_count=snapshot.service_count,
                        capacity_units=snapshot.capacity_units,
                        last_served_at=snapshot.last_served_at,
                    )
                )

            target = CommitteeTarget(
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
                supervisor_teacher_ids=frozenset(supervisor_ids),
            )
            return CommitteePlanRequest(
                policy_version=COMMITTEE_POLICY_VERSION,
                targets=(target,),
                teachers=tuple(planner_teachers),
            )

    def plan_attempt(self, attempt_id: str) -> CommitteePlanResult:
        """Plan one attempt without persisting a run or committee."""

        return self.planner.plan(self.build_plan_request(attempt_id))
