"""Committee model, read-surface, authorization, and projection tests."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from backend.modules.audit.models import AuditEvent
from backend.modules.committees.models import (
    Committee,
    CommitteeIssue,
    CommitteeMember,
    CommitteeReplacement,
    CommitteeRun,
)
from backend.modules.committees.policy import COMMITTEE_POLICY_VERSION
from backend.modules.committees.service import CommitteeService
from backend.modules.enrolment.models import TermEnrolment, ThesisAttempt
from backend.modules.identity.models import User
from backend.modules.identity.roles import Role
from backend.modules.notifications.models import OutboxEvent
from backend.modules.people.models import (
    Person,
    Student,
    Teacher,
    TeacherArea,
    TeacherAvailabilityExclusion,
    TeacherDegree,
)
from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    Degree,
    KnowledgeArea,
    Term,
)
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask, RegistrarTaskItem
from backend.modules.theses.models import Thesis, ThesisDegree, ThesisSupervisor
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    CommitteeIssueStatus,
    CommitteeMemberRole,
    CommitteeReplacementMode,
    CommitteeReplacementStatus,
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    CommitteeStatus,
    DefenceCallKind,
    RecordStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    TeacherAvailabilityReason,
    TeacherAvailabilityStatus,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTopicStatus,
)
from backend.shared.time import utc_now
from tests.support import complete_mfa, create_account, set_role_scopes

STUDENT_EMAIL = "committee.student@example.com"
MEMBER_EMAIL = "committee.member@example.com"
OTHER_TEACHER_EMAIL = "committee.other@example.com"
THIRD_TEACHER_EMAIL = "committee.third@example.com"
UNRELATED_TEACHER_EMAIL = "committee.unrelated@example.com"
COORDINATOR_EMAIL = "committee.coordinator@example.com"
EMPTY_COORDINATOR_EMAIL = "committee.coordinator.empty@example.com"
CLERK_ADMIN_EMAIL = "committee.clerkadmin@example.com"
VICE_EMAIL = "committee.vice@example.com"
PASSWORD = "Committee-Horse-Battery-2026!Aa"


@dataclass(frozen=True)
class CommitteeFixture:
    run_id: str
    committee_id: str
    thesis_id: str
    attempt_id: str
    member_teacher_id: str
    other_teacher_id: str
    degree_id: str
    current_term_id: str
    current_call_id: str
    previous_committee_id: str
    superseded_committee_id: str


def _login(client: TestClient, email: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    if response.json().get("next_step") == "MFA_SETUP":
        complete_mfa(client)


@contextmanager
def _client(app: FastAPI, email: str) -> Iterator[TestClient]:
    with TestClient(app) as client:
        _login(client, email)
        yield client


def _person(session, *, first: str, last: str, email: str) -> Person:
    person = Person(first_name=first, last_name=last, email=email)
    session.add(person)
    session.flush()
    return person


def _teacher(session, *, email: str, full_time: bool = True) -> Teacher:
    person = _person(session, first="Committee", last=email.split("@")[0], email=email)
    teacher = Teacher(
        person_id=person.id,
        full_time=full_time,
        status=RecordStatus.ACTIVE.value,
    )
    session.add(teacher)
    session.flush()
    return teacher


def _year(session, *, code: str, starts_on: date, ends_on: date) -> AcademicYear:
    year = AcademicYear(
        code=code,
        name=f"Committee year {code}",
        starts_on=starts_on,
        ends_on=ends_on,
        status=RecordStatus.ACTIVE.value,
    )
    session.add(year)
    session.flush()
    return year


def _term(
    session,
    *,
    year: AcademicYear,
    code: str,
    starts_on: date,
    ends_on: date,
) -> Term:
    term = Term(
        academic_year_id=year.id,
        code=code,
        name=f"Committee term {code}",
        sequence=1,
        starts_on=starts_on,
        ends_on=ends_on,
        inscription_deadline=datetime.combine(
            starts_on + (ends_on - starts_on) / 2, time(23, 59), tzinfo=UTC
        ),
        enrolment_opens_at=datetime.combine(starts_on, time(8), tzinfo=UTC),
        enrolment_closes_at=datetime.combine(
            starts_on + (ends_on - starts_on) / 2, time(23, 59), tzinfo=UTC
        ),
        status=RecordStatus.ACTIVE.value,
    )
    session.add(term)
    session.flush()
    return term


def _call(session, *, term: Term, code: str) -> DefenceCall:
    call = DefenceCall(
        term_id=term.id,
        code=code,
        name=f"Committee call {code}",
        kind=DefenceCallKind.ORDINARY.value,
        submission_deadline=datetime.combine(
            term.ends_on - (term.ends_on - term.starts_on) / 4, time(23, 59), tzinfo=UTC
        ),
        enrolment_opens_at=term.enrolment_opens_at,
        enrolment_closes_at=term.enrolment_closes_at,
        defence_starts_on=term.starts_on + (term.ends_on - term.starts_on) / 2,
        defence_ends_on=term.ends_on,
        status=RecordStatus.ACTIVE.value,
    )
    session.add(call)
    session.flush()
    return call


def _thesis(
    session,
    *,
    student: Student,
    teacher: Teacher,
    degree: Degree,
    area: KnowledgeArea,
    reference: str,
) -> Thesis:
    topic = ThesisTopic(
        owner_teacher_id=teacher.id,
        title=f"Committee thesis {reference}",
        abstract="Committee thesis abstract.",
        modality="A",
        main_area_id=area.id,
        status=ThesisTopicStatus.ASSIGNED.value,
    )
    session.add(topic)
    session.flush()
    thesis = Thesis(
        student_id=student.id,
        source_topic_id=topic.id,
        degree_id=degree.id,
        title=topic.title,
        abstract=topic.abstract,
        modality="A",
        main_area_id=area.id,
        credits=12,
        registrar_reference=reference,
        status=ThesisStatus.INSCRIBED.value,
    )
    session.add(thesis)
    session.flush()
    session.add(
        ThesisDegree(
            thesis_id=thesis.id,
            degree_id=degree.id,
            kind=ThesisDegreeKind.PRIMARY.value,
            code=degree.code,
            name=degree.name,
            level=degree.level,
            tfe_credits=12,
        )
    )
    return thesis


def _attempt(
    session,
    *,
    thesis: Thesis,
    student: Student,
    term: Term,
    call: DefenceCall,
    suffix: str,
    status: ThesisAttemptStatus = ThesisAttemptStatus.ENROLLED,
) -> ThesisAttempt:
    task = RegistrarTask(
        task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
        status=RegistrarTaskStatus.COMPLETED.value,
        thesis_id=thesis.id,
        student_name=student.person.display_name,
        degree_code="COM-DEG",
        title=thesis.title,
        modality=thesis.modality,
        credits=thesis.credits,
        approver_name="Committee Approver",
        dedupe_key=f"committee-task-{suffix}",
    )
    session.add(task)
    session.flush()
    event = RegistrarEvent(
        task_id=task.id,
        thesis_id=thesis.id,
        student_id=student.id,
        event_type=RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
        status=RegistrarEventStatus.APPLIED.value,
        external_reference=f"COM-INSC-{suffix}",
        academic_year_id=term.academic_year_id,
        dedupe_key=f"committee-event-{suffix}",
        applied_at=utc_now(),
    )
    session.add(event)
    session.flush()
    active = status in {
        ThesisAttemptStatus.ENROLLED,
        ThesisAttemptStatus.UNDER_REVIEW,
        ThesisAttemptStatus.APPROVED_FOR_DEFENCE,
        ThesisAttemptStatus.DEFENDED,
    }
    enrolment = TermEnrolment(
        student_id=student.id,
        thesis_id=thesis.id,
        term_id=term.id,
        status=(TermEnrolmentStatus.ACTIVE.value if active else TermEnrolmentStatus.CLOSED.value),
        terminal_at=None if active else utc_now(),
        terminal_reason=None if active else "TEST_FIXTURE",
    )
    session.add(enrolment)
    session.flush()
    attempt = ThesisAttempt(
        term_enrolment_id=enrolment.id,
        thesis_id=thesis.id,
        student_id=student.id,
        term_id=term.id,
        call_id=call.id,
        status=status.value,
        enrolment_source=ThesisAttemptEnrolmentSource.ORDINARY.value,
        enrolment_confirmed_at=utc_now(),
        registrar_event_id=event.id,
    )
    session.add(attempt)
    session.flush()
    return attempt


def _run(
    session,
    *,
    term: Term,
    call: DefenceCall,
    user_id: str,
    suffix: str,
) -> CommitteeRun:
    run = CommitteeRun(
        call_id=call.id,
        term_id=term.id,
        scope=CommitteeRunScope.CALL.value,
        trigger=CommitteeRunTrigger.MAIN.value,
        status=CommitteeRunStatus.COMPLETED.value,
        policy_version=COMMITTEE_POLICY_VERSION,
        parameters_json=json.dumps({"fairness_window_years": 2}),
        service_snapshot_json="[]",
        availability_snapshot_json="[]",
        diagnostics_json="[]",
        requested_by_user_id=user_id,
        started_at=utc_now(),
        completed_at=utc_now(),
    )
    session.add(run)
    session.flush()
    return run


def _committee(
    session,
    *,
    run: CommitteeRun,
    attempt: ThesisAttempt,
    status: CommitteeStatus = CommitteeStatus.ACTIVE,
    reused_from_committee_id: str | None = None,
) -> Committee:
    committee = Committee(
        run_id=run.id,
        attempt_id=attempt.id,
        term_id=attempt.term_id,
        call_id=attempt.call_id,
        status=status.value,
        policy_version=COMMITTEE_POLICY_VERSION,
        reused_from_committee_id=reused_from_committee_id,
    )
    session.add(committee)
    session.flush()
    return committee


def _member(
    session,
    *,
    committee: Committee,
    teacher: Teacher,
    role: CommitteeMemberRole,
    service_count: int = 0,
) -> CommitteeMember:
    member = CommitteeMember(
        committee_id=committee.id,
        teacher_id=teacher.id,
        role=role.value,
        full_time_snapshot=teacher.full_time,
        area_ids_snapshot=json.dumps(["area-1"]),
        degree_ids_snapshot=json.dumps(["degree-1"]),
        service_count_snapshot=service_count,
        weighted_load_snapshot=Decimal("0.500000"),
        rule_trace_json=json.dumps(
            {
                "full_time": True,
                "degree": True,
                "area_rules": ["PRESIDENT_AREA", "MAIN_AREA"],
                "supervisor": False,
            }
        ),
    )
    session.add(member)
    session.flush()
    return member


def _seed(
    database: Database,
    *,
    with_previous_year: bool = False,
) -> CommitteeFixture:
    create_account(database, email=STUDENT_EMAIL, password=PASSWORD, roles=(Role.STUDENT,))
    create_account(database, email=MEMBER_EMAIL, password=PASSWORD, roles=(Role.TEACHER,))
    create_account(database, email=OTHER_TEACHER_EMAIL, password=PASSWORD, roles=(Role.TEACHER,))
    create_account(
        database,
        email=UNRELATED_TEACHER_EMAIL,
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )
    create_account(
        database,
        email=COORDINATOR_EMAIL,
        password=PASSWORD,
        roles=(Role.DEGREE_COORDINATOR,),
    )
    if with_previous_year:
        create_account(
            database,
            email="committee.previous.student@example.com",
            password=PASSWORD,
            roles=(Role.STUDENT,),
        )

    with database.write_session() as session:
        admin = session.scalar(select(User).where(User.login_id == "admin"))
        assert admin is not None
        degree = Degree(
            code="COM-DEG",
            name="Committee degree",
            level="UNDERGRADUATE",
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(code="COM-AREA", name="Committee area")
        session.add_all([degree, area])
        session.flush()
        current_year = _year(
            session,
            code="COM-2026",
            starts_on=date(2026, 9, 1),
            ends_on=date(2027, 8, 31),
        )
        current_term = _term(
            session,
            year=current_year,
            code="COM-T1",
            starts_on=date(2026, 9, 1),
            ends_on=date(2027, 1, 31),
        )
        current_call = _call(session, term=current_term, code="COM-ORD")

        student = session.scalar(select(Student).where(Student.person.has(email=STUDENT_EMAIL)))
        assert student is not None
        student.degree_id = degree.id
        member = session.scalar(select(Teacher).where(Teacher.person.has(email=MEMBER_EMAIL)))
        assert member is not None
        other = session.scalar(select(Teacher).where(Teacher.person.has(email=OTHER_TEACHER_EMAIL)))
        assert other is not None
        third = _teacher(session, email="committee.third@example.com")
        for teacher in (member, other):
            session.add(TeacherArea(teacher_id=teacher.id, area_id=area.id))
        for teacher in (member, other, third):
            session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree.id))
        thesis = _thesis(
            session,
            student=student,
            teacher=member,
            degree=degree,
            area=area,
            reference="COM-THESIS-1",
        )
        attempt = _attempt(
            session,
            thesis=thesis,
            student=student,
            term=current_term,
            call=current_call,
            suffix="CURRENT",
        )
        run = _run(
            session, term=current_term, call=current_call, user_id=admin.id, suffix="CURRENT"
        )
        committee = _committee(session, run=run, attempt=attempt)
        for teacher, role in (
            (member, CommitteeMemberRole.PRESIDENT),
            (other, CommitteeMemberRole.FIRST_VOCAL),
            (third, CommitteeMemberRole.SECOND_VOCAL),
        ):
            _member(session, committee=committee, teacher=teacher, role=role)

        superseded_run = _run(
            session,
            term=current_term,
            call=current_call,
            user_id=admin.id,
            suffix="SUPERSEDED",
        )
        superseded = _committee(
            session,
            run=superseded_run,
            attempt=attempt,
            status=CommitteeStatus.SUPERSEDED,
        )
        _member(
            session,
            committee=superseded,
            teacher=member,
            role=CommitteeMemberRole.PRESIDENT,
            service_count=0,
        )

        previous_committee_id = ""
        if with_previous_year:
            previous_year = _year(
                session,
                code="COM-2025",
                starts_on=date(2025, 9, 1),
                ends_on=date(2026, 8, 31),
            )
            previous_term = _term(
                session,
                year=previous_year,
                code="COM-P1",
                starts_on=date(2025, 9, 1),
                ends_on=date(2026, 1, 31),
            )
            previous_call = _call(session, term=previous_term, code="COM-P-ORD")
            previous_student = session.scalar(
                select(Student).where(
                    Student.person.has(email="committee.previous.student@example.com")
                )
            )
            assert previous_student is not None
            previous_student.degree_id = degree.id
            previous_thesis = _thesis(
                session,
                student=previous_student,
                teacher=member,
                degree=degree,
                area=area,
                reference="COM-THESIS-0",
            )
            previous_attempt = _attempt(
                session,
                thesis=previous_thesis,
                student=previous_student,
                term=previous_term,
                call=previous_call,
                suffix="PREVIOUS",
            )
            previous_run = _run(
                session,
                term=previous_term,
                call=previous_call,
                user_id=admin.id,
                suffix="PREVIOUS",
            )
            previous_committee = _committee(
                session,
                run=previous_run,
                attempt=previous_attempt,
            )
            _member(
                session,
                committee=previous_committee,
                teacher=member,
                role=CommitteeMemberRole.PRESIDENT,
            )
            previous_committee_id = previous_committee.id
            session.add(
                TeacherAvailabilityExclusion(
                    teacher_id=member.id,
                    term_id=current_term.id,
                    defence_call_id=current_call.id,
                    reason_category=TeacherAvailabilityReason.REDUCED_LOAD.value,
                    capacity_factor=Decimal("0.50"),
                    status=TeacherAvailabilityStatus.ACTIVE.value,
                    created_by=admin.id,
                    approved_by=admin.id,
                )
            )

        fixture = CommitteeFixture(
            run_id=run.id,
            committee_id=committee.id,
            thesis_id=thesis.id,
            attempt_id=attempt.id,
            member_teacher_id=member.id,
            other_teacher_id=other.id,
            degree_id=degree.id,
            current_term_id=current_term.id,
            current_call_id=current_call.id,
            previous_committee_id=previous_committee_id,
            superseded_committee_id=superseded.id,
        )

    create_account(
        database,
        email=THIRD_TEACHER_EMAIL,
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )
    create_account(
        database,
        email=CLERK_ADMIN_EMAIL,
        password=PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )
    create_account(
        database,
        email=VICE_EMAIL,
        password=PASSWORD,
        roles=(Role.VICEDEAN,),
    )
    set_role_scopes(
        database,
        email=COORDINATOR_EMAIL,
        role=Role.DEGREE_COORDINATOR,
        degree_ids=(fixture.degree_id,),
    )
    return fixture


@pytest.fixture
def committee_fixture(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> CommitteeFixture:
    del app, superuser_client
    return _seed(database, with_previous_year=True)


def test_committee_read_surfaces_and_object_access(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    run = admin.get(f"/api/v1/committee-runs/{committee_fixture.run_id}")
    assert run.status_code == 200, run.text
    body = run.json()
    assert body["status"] == "COMPLETED"
    assert body["policy_version"] == COMMITTEE_POLICY_VERSION
    assert body["assigned_count"] == 1
    assert body["target_count"] == 1
    assert body["committees"][0]["thesis_id"] == committee_fixture.thesis_id
    assert len(body["committees"][0]["members"]) == 3
    assert all(member["display_name"] for member in body["committees"][0]["members"])

    detail = admin.get(f"/api/v1/committees/{committee_fixture.committee_id}")
    assert detail.status_code == 200, detail.text
    committee = detail.json()
    assert committee["status"] == "ACTIVE"
    assert committee["policy_version"] == COMMITTEE_POLICY_VERSION
    assert {member["role"] for member in committee["members"]} == {
        "PRESIDENT",
        "FIRST_VOCAL",
        "SECOND_VOCAL",
    }
    assert all(member["display_name"] for member in committee["members"])

    with _client(app, STUDENT_EMAIL) as student:
        own = student.get(f"/api/v1/committees/{committee_fixture.committee_id}")
        assert own.status_code == 200, own.text
        denied = student.get(f"/api/v1/committee-runs/{committee_fixture.run_id}")
        assert denied.status_code == 403

    with _client(app, MEMBER_EMAIL) as member:
        assert member.get(f"/api/v1/committees/{committee_fixture.committee_id}").status_code == 200

    with _client(app, OTHER_TEACHER_EMAIL) as committee_member:
        thesis_read = committee_member.get(f"/api/v1/theses/{committee_fixture.thesis_id}")
        assert thesis_read.status_code == 200, thesis_read.text
        assert thesis_read.json()["id"] == committee_fixture.thesis_id

    with _client(app, UNRELATED_TEACHER_EMAIL) as unrelated:
        assert (
            unrelated.get(f"/api/v1/committees/{committee_fixture.committee_id}").status_code == 403
        )
        denied_thesis = unrelated.get(f"/api/v1/theses/{committee_fixture.thesis_id}")
        assert denied_thesis.status_code == 403, denied_thesis.text

    with _client(app, COORDINATOR_EMAIL) as coordinator:
        assert (
            coordinator.get(f"/api/v1/committees/{committee_fixture.committee_id}").status_code
            == 403
        )
        assert (
            coordinator.get(f"/api/v1/committee-runs/{committee_fixture.run_id}").status_code == 403
        )
    with _client(app, VICE_EMAIL) as vice:
        assert vice.get(f"/api/v1/committees/{committee_fixture.committee_id}").status_code == 403
        assert vice.get(f"/api/v1/committee-runs/{committee_fixture.run_id}").status_code == 403


def test_committee_console_lists_calls_runs_and_committees(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    calls = admin.get("/api/v1/committee-calls")
    assert calls.status_code == 200, calls.text
    assert any(call["id"] == committee_fixture.current_call_id for call in calls.json()["items"])

    runs = admin.get(f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committee-runs")
    assert runs.status_code == 200, runs.text
    run = next(item for item in runs.json()["items"] if item["id"] == committee_fixture.run_id)
    assert run["status"] == "COMPLETED"
    assert run["assigned_count"] == 1
    assert run["target_count"] == 1
    assert run["diagnostic_count"] == 0

    committees = admin.get(f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committees")
    assert committees.status_code == 200, committees.text
    committee = next(
        item for item in committees.json()["items"] if item["id"] == committee_fixture.committee_id
    )
    assert committee["thesis_title"]
    assert committee["student_name"]
    assert committee["member_count"] == 3
    assert all(member["display_name"] for member in committee["members"])

    console = admin.get("/api/v1/committee-console")
    assert console.status_code == 200, console.text
    console_body = console.json()
    assert console_body["default_call_id"] == console_body["calls"]["items"][0]["id"]
    assert any(item["id"] == committee_fixture.run_id for item in console_body["runs"]["items"])
    assert any(
        item["id"] == committee_fixture.committee_id for item in console_body["committees"]["items"]
    )

    with _client(app, COORDINATOR_EMAIL) as coordinator:
        for endpoint in (
            "/api/v1/committee-calls",
            "/api/v1/committee-console",
            f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committees",
            f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committee-runs",
            f"/api/v1/committee-runs/{committee_fixture.run_id}",
        ):
            denied = coordinator.get(endpoint)
            assert denied.status_code == 403, (endpoint, denied.text)

    with _client(app, VICE_EMAIL) as vice:
        for endpoint in (
            "/api/v1/committee-calls",
            "/api/v1/committee-console",
            f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committees",
            f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committee-runs",
            f"/api/v1/committee-runs/{committee_fixture.run_id}",
        ):
            denied = vice.get(endpoint)
            assert denied.status_code == 403, (endpoint, denied.text)

    create_account(
        database,
        email=EMPTY_COORDINATOR_EMAIL,
        password=PASSWORD,
        roles=(Role.DEGREE_COORDINATOR,),
    )
    with _client(app, EMPTY_COORDINATOR_EMAIL) as coordinator:
        for endpoint in (
            "/api/v1/committee-calls",
            "/api/v1/committee-console",
            f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committees",
            f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committee-runs",
            f"/api/v1/committee-runs/{committee_fixture.run_id}",
        ):
            denied = coordinator.get(endpoint)
            assert denied.status_code == 403, (endpoint, denied.text)

    with _client(app, MEMBER_EMAIL) as teacher:
        assert teacher.get("/api/v1/committee-calls").status_code == 403
        assert teacher.get("/api/v1/committee-console").status_code == 403
        assert (
            teacher.get(
                f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committees"
            ).status_code
            == 403
        )
        assert (
            teacher.get(
                f"/api/v1/defence-calls/{committee_fixture.current_call_id}/committee-runs"
            ).status_code
            == 403
        )
    with _client(app, STUDENT_EMAIL) as student:
        assert student.get("/api/v1/committee-calls").status_code == 403
        assert student.get("/api/v1/committee-console").status_code == 403


def test_committee_service_projection_uses_interim_measure(
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del superuser_client
    fixture = committee_fixture
    service = CommitteeService(database)
    snapshots = {
        snapshot.teacher_id: snapshot
        for snapshot in service.get_service_projection(fixture.current_term_id)
    }
    member = snapshots[fixture.member_teacher_id]
    assert member.service_count == 2
    assert member.capacity_units == Decimal("1.5")
    assert member.weighted_load == Decimal("2") / Decimal("1.5")
    assert set(member.committee_ids) == {
        fixture.previous_committee_id,
        fixture.committee_id,
    }
    assert fixture.superseded_committee_id not in member.committee_ids
    assert member.last_served_at is not None

    other = snapshots[fixture.other_teacher_id]
    assert other.service_count == 1
    assert other.capacity_units == Decimal("2")
    assert other.weighted_load == Decimal("0.5")


def test_single_attempt_planning_uses_the_pure_planner(
    database: Database,
    committee_fixture: CommitteeFixture,
) -> None:
    result = CommitteeService(database).plan_attempt(committee_fixture.attempt_id)

    assert result.assignments
    assert {member.role for member in result.assignments[0].members} == {
        CommitteeMemberRole.PRESIDENT,
        CommitteeMemberRole.FIRST_VOCAL,
        CommitteeMemberRole.SECOND_VOCAL,
    }
    assert result.diagnostics == ()


def test_committee_issue_filing_is_self_scoped(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "backend.modules.committees.service.utc_now",
        lambda: datetime(2026, 10, 1, 12, 0, tzinfo=UTC),
    )
    with database.read_session() as session:
        member = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_fixture.committee_id,
                CommitteeMember.teacher_id == committee_fixture.member_teacher_id,
            )
        )
        other = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_fixture.committee_id,
                CommitteeMember.teacher_id == committee_fixture.other_teacher_id,
            )
        )
        assert member is not None and other is not None
        member_id = member.id
        other_id = other.id

    with _client(app, MEMBER_EMAIL) as client:
        response = client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": client.cookies["tfemngr_csrf"]},
            json={
                "reason": "I cannot continue serving on this committee.",
            },
        )
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["status"] == "OPEN"
        assert body["teacher_id"] == committee_fixture.member_teacher_id
        assert body["committee_member_id"] == member_id

        other_target = client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": client.cookies["tfemngr_csrf"]},
            json={
                "committee_member_id": other_id,
                "reason": "Another member cannot serve.",
            },
        )
        assert other_target.status_code == 422, other_target.text
        assert other_target.json()["code"] == "VALIDATION_ERROR"

        inactive = client.post(
            f"/api/v1/committees/{committee_fixture.superseded_committee_id}/issues",
            headers={"X-CSRF-Token": client.cookies["tfemngr_csrf"]},
            json={"reason": "The committee has already been replaced."},
        )
        assert inactive.status_code == 409, inactive.text
        assert inactive.json()["code"] == "COMMITTEE_ISSUE_NOT_ACCEPTED"

        no_csrf = client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            json={"reason": "Missing CSRF."},
        )
        assert no_csrf.status_code == 403, no_csrf.text
        assert no_csrf.json()["code"] == "CSRF_INVALID"

    with database.read_session() as session:
        issue = session.get(CommitteeIssue, body["id"])
        assert issue is not None
        assert issue.reason == "I cannot continue serving on this committee."
        assert issue.committee_member_id == member_id
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "committee.issue.filed",
                AuditEvent.entity_id == body["id"],
            )
        )
        assert audit is not None

    with _client(app, UNRELATED_TEACHER_EMAIL) as unrelated:
        denied = unrelated.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": unrelated.cookies["tfemngr_csrf"]},
            json={"reason": "I am not involved in this committee."},
        )
        assert denied.status_code == 403, denied.text

    # A thesis supervisor who is not a committee member still cannot file.
    with database.write_session() as session:
        supervisor = session.scalar(
            select(Teacher).where(Teacher.person.has(email=UNRELATED_TEACHER_EMAIL))
        )
        assert supervisor is not None
        session.add(
            ThesisSupervisor(
                thesis_id=committee_fixture.thesis_id,
                teacher_id=supervisor.id,
                role="ADVISOR",
            )
        )
    with _client(app, UNRELATED_TEACHER_EMAIL) as supervisor_client:
        supervisor_denied = supervisor_client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": supervisor_client.cookies["tfemngr_csrf"]},
            json={"reason": "I have a conflict with this committee."},
        )
        assert supervisor_denied.status_code == 403, supervisor_denied.text


def test_single_member_replacement_approval_preserves_history(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "backend.modules.committees.service.utc_now",
        lambda: datetime(2026, 10, 1, 12, 0, tzinfo=UTC),
    )
    admin, headers, _ = superuser_client
    with database.read_session() as session:
        second_vocal = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_fixture.committee_id,
                CommitteeMember.role == CommitteeMemberRole.SECOND_VOCAL.value,
            )
        )
        assert second_vocal is not None

    with _client(app, THIRD_TEACHER_EMAIL) as second_vocal_client:
        issue_response = second_vocal_client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": second_vocal_client.cookies["tfemngr_csrf"]},
            json={"reason": "I cannot continue as the second vocal."},
        )
        assert issue_response.status_code == 201, issue_response.text
        issue_id = issue_response.json()["id"]
        denied = second_vocal_client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/replacements",
            headers={"X-CSRF-Token": second_vocal_client.cookies["tfemngr_csrf"]},
            json={
                "issue_id": issue_id,
                "reason": "I cannot continue as the second vocal.",
            },
        )
        assert denied.status_code == 403, denied.text

    accepted = admin.post(
        f"/api/v1/committee-issues/{issue_id}/accept",
        headers=headers,
        json={"version": issue_response.json()["version"]},
    )
    assert accepted.status_code == 200, accepted.text
    body = accepted.json()
    assert body["issue"]["status"] == "RESOLVED"
    replacement = body["replacement"]
    assert replacement is not None
    assert replacement["status"] == "COMPLETED"
    assert replacement["issue_id"] == issue_id
    assert replacement["replaced_committee_member_id"] == second_vocal.id
    assert replacement["new_committee_id"] is not None
    assert replacement["run_id"] is not None
    assert replacement["completed_by_user_id"] is not None
    assert replacement["completed_at"] is not None
    assert replacement["new_committee"]["status"] == "ACTIVE"
    assert len(replacement["new_committee"]["members"]) == 3
    assert replacement["old_committee"]["status"] == "SUPERSEDED"
    new_second_vocal = next(
        member
        for member in replacement["new_committee"]["members"]
        if member["role"] == "SECOND_VOCAL"
    )
    assert new_second_vocal["teacher_id"] != second_vocal.teacher_id

    with database.read_session() as session:
        old = session.get(Committee, committee_fixture.committee_id)
        assert old is not None
        assert old.status == "SUPERSEDED"
        assert old.superseded_by_id == replacement["new_committee_id"]
        issue = session.get(CommitteeIssue, issue_id)
        assert issue is not None
        assert issue.status == "RESOLVED"
        assert issue.committee_member_id == second_vocal.id
        assert issue.teacher_id == second_vocal.teacher_id
        assert issue.decided_by_user_id is not None
        assert issue.decided_at is not None
        run = session.get(CommitteeRun, replacement["run_id"])
        assert run is not None
        assert run.trigger == "REPLACEMENT"
        assert run.scope == "SINGLE_ATTEMPT"
        outbox = [
            json.loads(event.payload_json) for event in session.scalars(select(OutboxEvent)).all()
        ]
        assert any(
            payload["template_key"] == "defence-committee-replacement-unscheduled"
            for payload in outbox
        )
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert {
            "committee.issue.accepted",
            "committee.replacement.requested",
            "committee.replacement.completed",
            "committee.superseded",
            "committee.issue.resolved",
        } <= actions


def test_linked_replacement_must_replace_the_issue_member(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "backend.modules.committees.service.utc_now",
        lambda: datetime(2026, 10, 1, 12, 0, tzinfo=UTC),
    )
    admin, headers, _ = superuser_client
    with database.read_session() as session:
        member = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_fixture.committee_id,
                CommitteeMember.role == CommitteeMemberRole.PRESIDENT.value,
            )
        )
        other = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_fixture.committee_id,
                CommitteeMember.role == CommitteeMemberRole.FIRST_VOCAL.value,
            )
        )
        assert member is not None and other is not None
        member_id = member.id
        other_id = other.id

    with _client(app, MEMBER_EMAIL) as client:
        issue_response = client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": client.cookies["tfemngr_csrf"]},
            json={"reason": "I cannot continue serving."},
        )
        assert issue_response.status_code == 201, issue_response.text
        issue_id = issue_response.json()["id"]

    exceptional_with_issue = admin.post(
        f"/api/v1/committees/{committee_fixture.committee_id}/replacements",
        headers=headers,
        json={
            "issue_id": issue_id,
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": other_id,
            "reason": "Try to bypass the issue decision.",
        },
    )
    assert exceptional_with_issue.status_code == 422, exceptional_with_issue.text
    assert exceptional_with_issue.json()["code"] == "VALIDATION_ERROR"

    accepted = admin.post(
        f"/api/v1/committee-issues/{issue_id}/accept",
        headers=headers,
        json={"version": issue_response.json()["version"]},
    )
    assert accepted.status_code == 200, accepted.text
    replacement = accepted.json()["replacement"]
    assert replacement is not None
    assert replacement["replaced_committee_member_id"] == member_id
    assert replacement["scope"] == "SINGLE_MEMBER"
    assert replacement["issue_id"] == issue_id


def test_committee_issue_cutoff_is_call_scoped(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with database.read_session() as session:
        call = session.get(DefenceCall, committee_fixture.current_call_id)
        assert call is not None
        assert call.issue_cutoff_weeks == 2
        cutoff_date = call.defence_starts_on - timedelta(weeks=2)
    timezone = ZoneInfo("Europe/Andorra")
    cutoff = datetime.combine(cutoff_date, time.min, tzinfo=timezone).astimezone(UTC)
    now = [cutoff - timedelta(seconds=1)]
    monkeypatch.setattr(
        "backend.modules.committees.service.utc_now",
        lambda: now[0],
    )

    with _client(app, MEMBER_EMAIL) as client:
        accepted = client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": client.cookies["tfemngr_csrf"]},
            json={"reason": "Filed just before the cutoff."},
        )
        assert accepted.status_code == 201, accepted.text

        with database.write_session() as session:
            session.execute(delete(CommitteeIssue))

        now[0] = cutoff
        rejected = client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": client.cookies["tfemngr_csrf"]},
            json={"reason": "Filed at the cutoff."},
        )
        assert rejected.status_code == 409, rejected.text
        assert rejected.json()["code"] == "COMMITTEE_ISSUE_CUTOFF_PASSED"
        fields = {error["field"] for error in rejected.json()["errors"]}
        assert {"issue_cutoff_weeks", "issue_cutoff_date"} <= fields

    with database.write_session() as session:
        call = session.get(DefenceCall, committee_fixture.current_call_id)
        assert call is not None
        call.issue_cutoff_weeks = 0
        cutoff_zero = datetime.combine(
            call.defence_starts_on,
            time.min,
            tzinfo=timezone,
        ).astimezone(UTC)

    now[0] = cutoff_zero - timedelta(seconds=1)
    with _client(app, MEMBER_EMAIL) as client:
        accepted_zero = client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": client.cookies["tfemngr_csrf"]},
            json={"reason": "Filed just before a zero-week cutoff."},
        )
        assert accepted_zero.status_code == 201, accepted_zero.text

        with database.write_session() as session:
            session.execute(delete(CommitteeIssue))

        now[0] = cutoff_zero
        rejected_zero = client.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": client.cookies["tfemngr_csrf"]},
            json={"reason": "Filed at a zero-week cutoff."},
        )
        assert rejected_zero.status_code == 409, rejected_zero.text
        assert rejected_zero.json()["code"] == "COMMITTEE_ISSUE_CUTOFF_PASSED"


def test_replacement_mutations_require_csrf(
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    create = admin.post(
        f"/api/v1/committees/{committee_fixture.committee_id}/replacements",
        json={
            "scope": "FULL_COMMITTEE",
            "reason": "Missing CSRF.",
        },
    )
    assert create.status_code == 403, create.text
    assert create.json()["code"] == "CSRF_INVALID"

    accept = admin.post(
        "/api/v1/committee-issues/00000000-0000-0000-0000-000000000000/accept",
        json={"version": 1},
    )
    assert accept.status_code == 403, accept.text
    assert accept.json()["code"] == "CSRF_INVALID"

    dismiss = admin.post(
        "/api/v1/committee-issues/00000000-0000-0000-0000-000000000000/dismiss",
        json={"version": 1},
    )
    assert dismiss.status_code == 403, dismiss.text
    assert dismiss.json()["code"] == "CSRF_INVALID"

    retry = admin.post(
        "/api/v1/committee-replacements/00000000-0000-0000-0000-000000000000/retry",
        json={"version": 1},
    )
    assert retry.status_code == 403, retry.text
    assert retry.json()["code"] == "CSRF_INVALID"

    reject = admin.post(
        "/api/v1/committee-replacements/00000000-0000-0000-0000-000000000000/reject",
        json={"version": 1},
    )
    assert reject.status_code == 403, reject.text
    assert reject.json()["code"] == "CSRF_INVALID"


def test_full_replacement_without_candidates_creates_diagnostics(
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    requested = admin.post(
        f"/api/v1/committees/{committee_fixture.committee_id}/replacements",
        headers=headers,
        json={
            "scope": "FULL_COMMITTEE",
            "reason": "The committee as a whole has a conflict.",
        },
    )
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "PENDING"
    assert body["new_committee_id"] is None
    assert body["run_id"] is not None
    assert body["diagnostics"]
    with database.read_session() as session:
        task = session.scalar(
            select(RegistrarTask).where(
                RegistrarTask.dedupe_key == f"committee-run:{body['run_id']}"
            )
        )
        assert task is not None


def test_replacement_read_surface_and_object_access(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    with database.write_session() as session:
        admin_user = session.scalar(select(User).where(User.login_id == "admin"))
        assert admin_user is not None
        run = CommitteeRun(
            call_id=committee_fixture.current_call_id,
            term_id=committee_fixture.current_term_id,
            scope=CommitteeRunScope.SINGLE_ATTEMPT.value,
            trigger=CommitteeRunTrigger.REPLACEMENT.value,
            status=CommitteeRunStatus.COMPLETED.value,
            policy_version=COMMITTEE_POLICY_VERSION,
            parameters_json="{}",
            service_snapshot_json="[]",
            availability_snapshot_json="[]",
            diagnostics_json="[]",
            requested_by_user_id=admin_user.id,
            started_at=utc_now(),
            completed_at=utc_now(),
        )
        session.add(run)
        session.flush()
        issue = CommitteeIssue(
            committee_id=committee_fixture.committee_id,
            teacher_id=committee_fixture.member_teacher_id,
            created_by_user_id=admin_user.id,
            reason="Member cannot continue.",
            status=CommitteeIssueStatus.OPEN.value,
        )
        session.add(issue)
        session.flush()
        replacement = CommitteeReplacement(
            issue_id=issue.id,
            old_committee_id=committee_fixture.committee_id,
            run_id=run.id,
            mode=CommitteeReplacementMode.PRE_SCHEDULING.value,
            status=CommitteeReplacementStatus.PENDING.value,
            reason="Member cannot continue.",
            requested_by_user_id=admin_user.id,
            revalidation_json=json.dumps({"rules": ["FULL_TIME", "AREA"]}),
            diagnostics_json="[]",
        )
        session.add(replacement)
        session.flush()
        replacement_id = replacement.id

    response = admin.get(f"/api/v1/committee-replacements/{replacement_id}")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "PENDING"
    assert body["mode"] == "PRE_SCHEDULING"
    assert body["run_id"] is not None
    assert body["issue"]["status"] == "OPEN"
    assert body["old_committee"]["id"] == committee_fixture.committee_id
    assert body["new_committee"] is None
    assert body["revalidation"] == {"rules": ["FULL_TIME", "AREA"]}

    with _client(app, STUDENT_EMAIL) as student:
        denied = student.get(f"/api/v1/committee-replacements/{replacement_id}")
        assert denied.status_code == 403, denied.text

    with _client(app, CLERK_ADMIN_EMAIL) as clerk_admin:
        allowed = clerk_admin.get(f"/api/v1/committee-replacements/{replacement_id}")
        assert allowed.status_code == 200, allowed.text

    with _client(app, UNRELATED_TEACHER_EMAIL) as unrelated:
        assert unrelated.get(f"/api/v1/committee-replacements/{replacement_id}").status_code == 403


def test_committee_member_roles_and_active_committee_are_unique(
    database: Database,
    committee_fixture: CommitteeFixture,
) -> None:
    with pytest.raises(IntegrityError), database.write_session() as session:
        run = _run(
            session,
            term=session.get(Term, committee_fixture.current_term_id),
            call=session.get(DefenceCall, committee_fixture.current_call_id),
            user_id=session.scalar(select(User).where(User.login_id == "admin")).id,
            suffix="CONFLICT",
        )
        attempt = session.get(ThesisAttempt, committee_fixture.attempt_id)
        assert attempt is not None
        _committee(session, run=run, attempt=attempt)

    with pytest.raises(IntegrityError), database.write_session() as session:
        committee = session.get(Committee, committee_fixture.committee_id)
        teacher = session.get(Teacher, committee_fixture.other_teacher_id)
        assert committee is not None and teacher is not None
        _member(
            session,
            committee=committee,
            teacher=teacher,
            role=CommitteeMemberRole.PRESIDENT,
        )


def test_committee_reviewer_queues(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "backend.modules.committees.service.utc_now",
        lambda: datetime(2026, 10, 1, 12, 0, tzinfo=UTC),
    )
    admin, headers, _ = superuser_client
    with _client(app, THIRD_TEACHER_EMAIL) as member:
        issue = member.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": member.cookies["tfemngr_csrf"]},
            json={"reason": "Review queue issue."},
        )
        assert issue.status_code == 201, issue.text
        issue_body = issue.json()

    accepted = admin.post(
        f"/api/v1/committee-issues/{issue_body['id']}/accept",
        headers=headers,
        json={"version": issue_body["version"]},
    )
    assert accepted.status_code == 200, accepted.text
    replacement_body = accepted.json()["replacement"]
    assert replacement_body is not None
    assert accepted.json()["issue"]["status"] == "RESOLVED"
    assert replacement_body["status"] == "COMPLETED"

    issues = admin.get("/api/v1/committee-issues")
    assert issues.status_code == 200, issues.text
    assert issues.json()["total"] == 1, issues.json()
    assert issues.json()["items"][0]["id"] == issue_body["id"]
    assert issues.json()["items"][0]["thesis_id"] == committee_fixture.thesis_id
    assert issues.json()["items"][0]["committee_member_id"] == issue_body["committee_member_id"]
    assert issues.json()["items"][0]["status"] == "RESOLVED"
    assert issues.json()["items"][0]["replacement_id"] == replacement_body["id"]

    unresolved = admin.get("/api/v1/committee-issues", params={"unresolved": True})
    assert unresolved.json()["total"] == 0

    resolved = admin.get("/api/v1/committee-issues", params={"status": "RESOLVED"})
    assert resolved.json()["total"] == 1

    replacements = admin.get("/api/v1/committee-replacements")
    assert replacements.status_code == 200, replacements.text
    assert replacements.json()["total"] == 1, replacements.json()
    assert replacements.json()["items"][0]["id"] == replacement_body["id"]
    assert replacements.json()["items"][0]["thesis_id"] == committee_fixture.thesis_id
    assert replacements.json()["items"][0]["status"] == "COMPLETED"
    assert replacements.json()["items"][0]["diagnostic_count"] == 0

    with _client(app, VICE_EMAIL) as vice:
        assert vice.get("/api/v1/committee-issues").status_code == 200
        denied_replacements = vice.get("/api/v1/committee-replacements")
        assert denied_replacements.status_code == 403, denied_replacements.text
    with _client(app, CLERK_ADMIN_EMAIL) as clerk_admin:
        denied_issues = clerk_admin.get("/api/v1/committee-issues")
        assert denied_issues.status_code == 403, denied_issues.text
        assert clerk_admin.get("/api/v1/committee-replacements").status_code == 200
    with _client(app, MEMBER_EMAIL) as member:
        assert member.get("/api/v1/committee-issues").status_code == 403
        assert member.get("/api/v1/committee-replacements").status_code == 403
    with _client(app, STUDENT_EMAIL) as student:
        assert student.get("/api/v1/committee-issues").status_code == 403
        assert student.get("/api/v1/committee-replacements").status_code == 403


def test_duplicate_issue_filing_is_rejected_for_the_service(
    app: FastAPI,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "backend.modules.committees.service.utc_now",
        lambda: datetime(2026, 10, 1, 12, 0, tzinfo=UTC),
    )
    with _client(app, MEMBER_EMAIL) as member:
        first = member.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": member.cookies["tfemngr_csrf"]},
            json={"reason": "The first issue."},
        )
        assert first.status_code == 201, first.text
        duplicate = member.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": member.cookies["tfemngr_csrf"]},
            json={"reason": "A second issue for the same service."},
        )
        assert duplicate.status_code == 409, duplicate.text
        assert duplicate.json()["code"] == "COMMITTEE_ISSUE_ALREADY_FILED"

    admin, headers, _ = superuser_client
    dismissed = admin.post(
        f"/api/v1/committee-issues/{first.json()['id']}/dismiss",
        headers=headers,
        json={"version": first.json()["version"]},
    )
    assert dismissed.status_code == 200, dismissed.text
    assert dismissed.json()["status"] == "DISMISSED"

    with _client(app, MEMBER_EMAIL) as member:
        after_dismissal = member.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": member.cookies["tfemngr_csrf"]},
            json={"reason": "Try to file again after dismissal."},
        )
        assert after_dismissal.status_code == 409, after_dismissal.text
        assert after_dismissal.json()["code"] == "COMMITTEE_ISSUE_ALREADY_FILED"


def test_issue_dismissal_notifies_the_reporting_teacher(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "backend.modules.committees.service.utc_now",
        lambda: datetime(2026, 10, 1, 12, 0, tzinfo=UTC),
    )
    with _client(app, MEMBER_EMAIL) as member:
        issue = member.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": member.cookies["tfemngr_csrf"]},
            json={"reason": "Please dismiss this issue."},
        )
        assert issue.status_code == 201, issue.text

    admin, headers, _ = superuser_client
    dismissed = admin.post(
        f"/api/v1/committee-issues/{issue.json()['id']}/dismiss",
        headers=headers,
        json={
            "version": issue.json()["version"],
            "reason": "The committee service is unchanged.",
        },
    )
    assert dismissed.status_code == 200, dismissed.text
    body = dismissed.json()
    assert body["status"] == "DISMISSED"
    assert body["decision_reason"] == "The committee service is unchanged."
    assert body["decided_by_user_id"] is not None
    assert body["decided_at"] is not None

    with database.read_session() as session:
        events = [
            json.loads(event.payload_json) for event in session.scalars(select(OutboxEvent)).all()
        ]
        dismissed_events = [
            event for event in events if event["template_key"] == "committee-issue-dismissed"
        ]
        assert len(dismissed_events) == 1
        assert dismissed_events[0]["recipient"] == MEMBER_EMAIL
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert "committee.issue.dismissed" in actions


def test_pending_replacement_retry_and_reject(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "backend.modules.committees.service.utc_now",
        lambda: datetime(2026, 10, 1, 12, 0, tzinfo=UTC),
    )
    with _client(app, MEMBER_EMAIL) as member:
        issue = member.post(
            f"/api/v1/committees/{committee_fixture.committee_id}/issues",
            headers={"X-CSRF-Token": member.cookies["tfemngr_csrf"]},
            json={"reason": "The president cannot continue."},
        )
        assert issue.status_code == 201, issue.text

    admin, headers, _ = superuser_client
    accepted = admin.post(
        f"/api/v1/committee-issues/{issue.json()['id']}/accept",
        headers=headers,
        json={"version": issue.json()["version"]},
    )
    assert accepted.status_code == 200, accepted.text
    accepted_body = accepted.json()
    assert accepted_body["issue"]["status"] == "REPLACEMENT_PENDING"
    replacement = accepted_body["replacement"]
    assert replacement["status"] == "PENDING", replacement
    assert replacement["diagnostics"]

    retried = admin.post(
        f"/api/v1/committee-replacements/{replacement['id']}/retry",
        headers=headers,
        json={"version": replacement["version"]},
    )
    assert retried.status_code == 200, retried.text
    retried_body = retried.json()
    assert retried_body["status"] == "PENDING"

    rejected = admin.post(
        f"/api/v1/committee-replacements/{replacement['id']}/reject",
        headers=headers,
        json={
            "version": retried_body["version"],
            "reason": "No eligible replacement exists.",
        },
    )
    assert rejected.status_code == 200, rejected.text
    rejected_body = rejected.json()
    assert rejected_body["status"] == "REJECTED"
    assert rejected_body["decision_reason"] == "No eligible replacement exists."

    with database.read_session() as session:
        stored_issue = session.get(CommitteeIssue, issue.json()["id"])
        assert stored_issue is not None
        assert stored_issue.status == "DISMISSED"
        items = list(session.scalars(select(RegistrarTaskItem)).all())
        assert items
        assert all(item.status == "CANCELLED" for item in items)
        task = session.get(RegistrarTask, items[0].task_id)
        assert task is not None
        assert task.status == "COMPLETED"
        events = [
            json.loads(event.payload_json) for event in session.scalars(select(OutboxEvent)).all()
        ]
        assert any(
            event["template_key"] == "committee-issue-replacement-failed" for event in events
        )
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert {
            "committee.issue.accepted",
            "committee.replacement.diagnostics",
            "committee.replacement.rejected",
            "committee.issue.dismissed",
        } <= actions


def test_exceptional_replacement_completes_immediately(
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    with database.read_session() as session:
        second_vocal = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_fixture.committee_id,
                CommitteeMember.role == CommitteeMemberRole.SECOND_VOCAL.value,
            )
        )
        assert second_vocal is not None

    created = admin.post(
        f"/api/v1/committees/{committee_fixture.committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": second_vocal.id,
            "reason": "Exceptional replacement for the second vocal.",
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["status"] == "COMPLETED", body
    assert body["new_committee_id"] is not None
    assert body["completed_by_user_id"] is not None
    assert body["completed_at"] is not None
    assert body["issue_id"] is None

    with database.read_session() as session:
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert "committee.replacement.completed" in actions
        events = [
            json.loads(event.payload_json) for event in session.scalars(select(OutboxEvent)).all()
        ]
        assert any(
            event["template_key"] == "defence-committee-replacement-unscheduled" for event in events
        )


def test_replacement_cannot_reuse_a_previously_discarded_member(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del app
    admin, headers, _ = superuser_client
    with database.read_session() as session:
        second_vocal = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_fixture.committee_id,
                CommitteeMember.role == CommitteeMemberRole.SECOND_VOCAL.value,
            )
        )
        assert second_vocal is not None
        original_member_id = second_vocal.id
        original_teacher_id = second_vocal.teacher_id

    first = admin.post(
        f"/api/v1/committees/{committee_fixture.committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": original_member_id,
            "reason": "The second vocal cannot continue.",
        },
    )
    assert first.status_code == 201, first.text
    first_body = first.json()
    assert first_body["status"] == "COMPLETED", first_body
    new_committee_id = first_body["new_committee_id"]
    assert new_committee_id is not None
    new_second_vocal = next(
        member
        for member in first_body["new_committee"]["members"]
        if member["role"] == "SECOND_VOCAL"
    )
    assert new_second_vocal["teacher_id"] != original_teacher_id

    second = admin.post(
        f"/api/v1/committees/{new_committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": new_second_vocal["id"],
            "requested_teacher_id": original_teacher_id,
            "reason": "The new second vocal cannot continue.",
        },
    )
    assert second.status_code == 201, second.text
    second_body = second.json()
    assert second_body["status"] == "PENDING", second_body
    assert second_body["new_committee_id"] is None
    rules = {
        rule for diagnostic in second_body["diagnostics"] for rule in diagnostic["blocking_rules"]
    }
    assert "PREVIOUS_MEMBER_EXCLUDED" in rules


def test_automatic_replacement_selection_excludes_discarded_members(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del app
    admin, headers, _ = superuser_client
    with database.read_session() as session:
        second_vocal = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_fixture.committee_id,
                CommitteeMember.role == CommitteeMemberRole.SECOND_VOCAL.value,
            )
        )
        assert second_vocal is not None
        original_member_id = second_vocal.id
        original_teacher_id = second_vocal.teacher_id

    first = admin.post(
        f"/api/v1/committees/{committee_fixture.committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": original_member_id,
            "reason": "The second vocal cannot continue.",
        },
    )
    assert first.status_code == 201, first.text
    first_body = first.json()
    assert first_body["status"] == "COMPLETED", first_body
    new_committee_id = first_body["new_committee_id"]
    assert new_committee_id is not None
    new_second_vocal = next(
        member
        for member in first_body["new_committee"]["members"]
        if member["role"] == "SECOND_VOCAL"
    )
    assert new_second_vocal["teacher_id"] != original_teacher_id
    keep_teacher_ids = {member["teacher_id"] for member in first_body["old_committee"]["members"]}
    assert original_teacher_id in keep_teacher_ids

    with database.write_session() as session:
        for teacher in session.scalars(select(Teacher)).all():
            if teacher.id not in keep_teacher_ids:
                teacher.status = RecordStatus.DISABLED.value

    second = admin.post(
        f"/api/v1/committees/{new_committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": new_second_vocal["id"],
            "reason": "The new second vocal cannot continue.",
        },
    )
    assert second.status_code == 201, second.text
    second_body = second.json()
    assert second_body["status"] == "PENDING", second_body
    assert second_body["new_committee_id"] is None
    rules = {
        rule for diagnostic in second_body["diagnostics"] for rule in diagnostic["blocking_rules"]
    }
    assert "PREVIOUS_MEMBER_EXCLUDED" in rules


def test_replacement_candidate_list_excludes_current_and_discarded_members(
    app: FastAPI,
    database: Database,
    committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    with database.read_session() as session:
        second_vocal = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_fixture.committee_id,
                CommitteeMember.role == CommitteeMemberRole.SECOND_VOCAL.value,
            )
        )
        assert second_vocal is not None
        original_member_id = second_vocal.id
        original_teacher_id = second_vocal.teacher_id
        current_teacher_ids = {
            member.teacher_id
            for member in session.scalars(
                select(CommitteeMember).where(
                    CommitteeMember.committee_id == committee_fixture.committee_id
                )
            ).all()
        }

    candidates = admin.get(
        f"/api/v1/committees/{committee_fixture.committee_id}/replacement-candidates",
        params={"replaced_member_id": original_member_id},
    )
    assert candidates.status_code == 200, candidates.text
    body = candidates.json()
    candidate_ids = {item["teacher_id"] for item in body["items"]}
    assert body["total"] == len(body["items"])
    assert original_teacher_id not in candidate_ids
    assert candidate_ids.isdisjoint(current_teacher_ids)

    if body["items"]:
        candidate = body["items"][0]
        searched = admin.get(
            f"/api/v1/committees/{committee_fixture.committee_id}/replacement-candidates",
            params={
                "replaced_member_id": original_member_id,
                "search": candidate["display_name"].split()[0],
            },
        )
        assert searched.status_code == 200, searched.text
        searched_body = searched.json()
        assert candidate["teacher_id"] in {item["teacher_id"] for item in searched_body["items"]}
        paged = admin.get(
            f"/api/v1/committees/{committee_fixture.committee_id}/replacement-candidates",
            params={
                "replaced_member_id": original_member_id,
                "limit": 1,
                "offset": 0,
            },
        )
        assert paged.status_code == 200, paged.text
        paged_body = paged.json()
        assert paged_body["total"] == body["total"]
        assert len(paged_body["items"]) <= 1
    no_match = admin.get(
        f"/api/v1/committees/{committee_fixture.committee_id}/replacement-candidates",
        params={
            "replaced_member_id": original_member_id,
            "search": "NO-SUCH-REPLACEMENT-CANDIDATE",
        },
    )
    assert no_match.status_code == 200, no_match.text
    assert no_match.json() == {"items": [], "total": 0}

    first = admin.post(
        f"/api/v1/committees/{committee_fixture.committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": original_member_id,
            "reason": "The second vocal cannot continue.",
        },
    )
    assert first.status_code == 201, first.text
    first_body = first.json()
    assert first_body["status"] == "COMPLETED", first_body
    new_committee_id = first_body["new_committee_id"]
    assert new_committee_id is not None
    new_second_vocal = next(
        member
        for member in first_body["new_committee"]["members"]
        if member["role"] == "SECOND_VOCAL"
    )

    after = admin.get(
        f"/api/v1/committees/{new_committee_id}/replacement-candidates",
        params={"replaced_member_id": new_second_vocal["id"]},
    )
    assert after.status_code == 200, after.text
    after_ids = {item["teacher_id"] for item in after.json()["items"]}
    assert original_teacher_id not in after_ids

    with _client(app, MEMBER_EMAIL) as teacher:
        denied = teacher.get(
            f"/api/v1/committees/{new_committee_id}/replacement-candidates",
            params={"replaced_member_id": new_second_vocal["id"]},
        )
        assert denied.status_code == 403, denied.text
    with _client(app, VICE_EMAIL) as vice:
        denied = vice.get(
            f"/api/v1/committees/{new_committee_id}/replacement-candidates",
            params={"replaced_member_id": new_second_vocal["id"]},
        )
        assert denied.status_code == 403, denied.text
    with _client(app, CLERK_ADMIN_EMAIL) as clerk_admin:
        allowed = clerk_admin.get(
            f"/api/v1/committees/{new_committee_id}/replacement-candidates",
            params={"replaced_member_id": new_second_vocal["id"]},
        )
        assert allowed.status_code == 200, allowed.text
    with _client(app, STUDENT_EMAIL) as student:
        denied = student.get(
            f"/api/v1/committees/{new_committee_id}/replacement-candidates",
            params={"replaced_member_id": new_second_vocal["id"]},
        )
        assert denied.status_code == 403, denied.text
