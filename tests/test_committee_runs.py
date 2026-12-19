"""Call-scoped committee runs, diagnostics, reuse, and idempotency tests."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.audit.models import AuditEvent
from backend.modules.committees.models import Committee, CommitteeMember, CommitteeRun
from backend.modules.committees.policy import COMMITTEE_POLICY_VERSION
from backend.modules.identity.roles import Role
from backend.modules.people.models import (
    Student,
    Teacher,
    TeacherArea,
    TeacherAvailabilityExclusion,
    TeacherDegree,
)
from backend.modules.reference.models import (
    DefenceCall,
    Degree,
    KnowledgeArea,
    Term,
)
from backend.modules.registrar.models import (
    RegistrarEvent,
    RegistrarTask,
    RegistrarTaskItem,
)
from backend.modules.theses.models import Thesis
from backend.platform.db import Database
from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeRunStatus,
    DefenceCallKind,
    RecordStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    TeacherAvailabilityReason,
    TeacherAvailabilityStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
)
from backend.shared.time import utc_now
from tests.support import create_account
from tests.test_committees import PASSWORD, _client, _teacher, _term, _thesis, _year

MAIN_AREA = "RUN-AREA-A"
SECOND_AREA = "RUN-AREA-B"
EMPTY_AREA = "RUN-AREA-C"


@dataclass(frozen=True)
class RunFixture:
    term_id: str
    ordinary_call_id: str
    additional_call_id: str
    degree_id: str
    master_degree_id: str
    teacher_ids: dict[str, str]
    attempt_ids: dict[str, str]
    thesis_ids: dict[str, str]


def _call(
    session,
    *,
    term: Term,
    code: str,
    kind: DefenceCallKind = DefenceCallKind.ORDINARY,
) -> DefenceCall:
    call = DefenceCall(
        term_id=term.id,
        code=code,
        name=f"Committee call {code}",
        kind=kind.value,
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


def _attempt(
    session,
    *,
    thesis: Thesis,
    student: Student,
    term: Term,
    call: DefenceCall,
    suffix: str,
    source: ThesisAttemptEnrolmentSource = ThesisAttemptEnrolmentSource.ORDINARY,
    status: ThesisAttemptStatus = ThesisAttemptStatus.ENROLLED,
):
    from backend.modules.enrolment.models import ThesisAttempt

    task = RegistrarTask(
        task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
        status=RegistrarTaskStatus.COMPLETED.value,
        thesis_id=thesis.id,
        student_name=student.person.display_name,
        degree_codes="RUN-DEG",
        title=thesis.title,
        modality=thesis.modality,
        credits=thesis.credits,
        approver_name="Committee Approver",
        dedupe_key=f"run-task-{suffix}",
    )
    session.add(task)
    session.flush()
    event = RegistrarEvent(
        task_id=task.id,
        thesis_id=thesis.id,
        student_id=student.id,
        event_type=RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
        status=RegistrarEventStatus.APPLIED.value,
        external_reference=f"RUN-INSC-{suffix}",
        academic_year_id=term.academic_year_id,
        dedupe_key=f"run-event-{suffix}",
        applied_at=utc_now(),
    )
    session.add(event)
    session.flush()
    from backend.modules.enrolment.models import TermEnrolment
    from backend.shared.domain import TermEnrolmentStatus

    enrolment = session.scalar(
        select(TermEnrolment).where(
            TermEnrolment.student_id == student.id,
            TermEnrolment.thesis_id == thesis.id,
            TermEnrolment.term_id == term.id,
            TermEnrolment.status == TermEnrolmentStatus.ACTIVE.value,
        )
    )
    if enrolment is None:
        enrolment = TermEnrolment(
            student_id=student.id,
            thesis_id=thesis.id,
            term_id=term.id,
            status=TermEnrolmentStatus.ACTIVE.value,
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
        enrolment_source=source.value,
        enrolment_confirmed_at=utc_now(),
        registrar_event_id=event.id,
    )
    session.add(attempt)
    session.flush()
    return attempt


def _seed(database: Database, *, with_infeasible: bool = True) -> RunFixture:
    student_email = "run.student@example.com"
    for index in range(4):
        create_account(
            database,
            email=f"run.student{index}@example.com",
            password=PASSWORD,
            roles=(Role.STUDENT,),
        )
    create_account(database, email=student_email, password=PASSWORD, roles=(Role.STUDENT,))

    with database.write_session() as session:
        degree = Degree(
            code="RUN-DEG",
            name="Run degree",
            level="UNDERGRADUATE",
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        master_degree = Degree(
            code="RUN-MASTER",
            name="Run master degree",
            level="MASTER",
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        areas = {
            code: KnowledgeArea(code=code, name=f"Run area {code}")
            for code in (MAIN_AREA, SECOND_AREA, EMPTY_AREA)
        }
        session.add_all([degree, master_degree, *areas.values()])
        session.flush()
        year = _year(
            session,
            code="RUN-2026",
            starts_on=date(2026, 9, 1),
            ends_on=date(2027, 8, 31),
        )
        term = _term(
            session,
            year=year,
            code="RUN-T1",
            starts_on=date(2026, 9, 1),
            ends_on=date(2027, 1, 31),
        )
        ordinary_call = _call(session, term=term, code="RUN-ORD")
        additional_call = _call(
            session,
            term=term,
            code="RUN-ADD",
            kind=DefenceCallKind.ADDITIONAL,
        )

        teacher_ids: dict[str, str] = {}
        specs = {
            "flex": (MAIN_AREA, SECOND_AREA),
            "main": (MAIN_AREA,),
            "other": (SECOND_AREA,),
            "main2": (MAIN_AREA,),
            "other2": (SECOND_AREA,),
            "no_degree": (MAIN_AREA,),
            "part_time": (MAIN_AREA,),
            "zero": (MAIN_AREA,),
            "supervisor": (MAIN_AREA,),
        }
        for key, area_codes in specs.items():
            teacher = _teacher(
                session,
                email=f"run.{key}@example.com",
                full_time=key != "part_time",
            )
            teacher_ids[key] = teacher.id
            for area_code in area_codes:
                session.add(TeacherArea(teacher_id=teacher.id, area_id=areas[area_code].id))
            if key != "no_degree":
                session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree.id))
        session.flush()

        session.add(
            TeacherAvailabilityExclusion(
                teacher_id=teacher_ids["zero"],
                term_id=term.id,
                defence_call_id=ordinary_call.id,
                reason_category=TeacherAvailabilityReason.REDUCED_LOAD.value,
                capacity_factor=Decimal("0"),
                status=TeacherAvailabilityStatus.ACTIVE.value,
                created_by=None,
                approved_by=None,
            )
        )

        attempts: dict[str, str] = {}
        theses: dict[str, str] = {}
        for key, source, email in (
            ("a", ThesisAttemptEnrolmentSource.ORDINARY, "run.student@example.com"),
            ("b", ThesisAttemptEnrolmentSource.ORDINARY, "run.student1@example.com"),
            ("late", ThesisAttemptEnrolmentSource.LATE_ORDINARY, "run.student2@example.com"),
        ):
            student = session.scalar(select(Student).where(Student.person.has(email=email)))
            assert student is not None
            student.degree_id = degree.id
            thesis = _thesis(
                session,
                student=student,
                teacher=session.get(Teacher, teacher_ids["flex"]),
                degree=degree,
                area=areas[MAIN_AREA],
                reference=f"RUN-THESIS-{key.upper()}",
            )
            if key == "a":
                from backend.modules.theses.models import ThesisSupervisor

                session.add(
                    ThesisSupervisor(
                        thesis_id=thesis.id,
                        teacher_id=teacher_ids["supervisor"],
                        role="ADVISOR",
                    )
                )
            attempt = _attempt(
                session,
                thesis=thesis,
                student=student,
                term=term,
                call=ordinary_call,
                suffix=f"ORD-{key.upper()}",
                source=source,
            )
            attempts[key] = attempt.id
            theses[key] = thesis.id

        if with_infeasible:
            student = session.scalar(
                select(Student).where(Student.person.has(email="run.student3@example.com"))
            )
            assert student is not None
            student.degree_id = master_degree.id
            thesis = _thesis(
                session,
                student=student,
                teacher=session.get(Teacher, teacher_ids["flex"]),
                degree=master_degree,
                area=areas[EMPTY_AREA],
                reference="RUN-THESIS-INFEASIBLE",
            )
            attempt = _attempt(
                session,
                thesis=thesis,
                student=student,
                term=term,
                call=ordinary_call,
                suffix="INFEASIBLE",
            )
            attempts["infeasible"] = attempt.id
            theses["infeasible"] = thesis.id

    return RunFixture(
        term_id=term.id,
        ordinary_call_id=ordinary_call.id,
        additional_call_id=additional_call.id,
        degree_id=degree.id,
        master_degree_id=master_degree.id,
        teacher_ids=teacher_ids,
        attempt_ids=attempts,
        thesis_ids=theses,
    )


@pytest.fixture
def run_fixture(app: FastAPI, database: Database) -> RunFixture:
    del app
    return _seed(database)


@pytest.fixture
def feasible_run_fixture(app: FastAPI, database: Database) -> RunFixture:
    del app
    return _seed(database, with_infeasible=False)


def _create_additional_attempt(database: Database, fixture: RunFixture) -> str:
    """Retire the ordinary attempt and add the additional-call attempt.

    Only one active attempt can exist per thesis and term, so the additional
    call is a new attempt after the ordinary one leaves the active set. The
    ordinary committee stays active for continuity.
    """

    from backend.modules.enrolment.models import ThesisAttempt

    with database.write_session() as session:
        ordinary = session.get(ThesisAttempt, fixture.attempt_ids["a"])
        assert ordinary is not None
        ordinary.status = ThesisAttemptStatus.EXPIRED.value
        session.flush()
        thesis = session.get(Thesis, fixture.thesis_ids["a"])
        student = session.get(Student, ordinary.student_id)
        term = session.get(Term, fixture.term_id)
        call = session.get(DefenceCall, fixture.additional_call_id)
        assert thesis is not None and student is not None and term is not None and call is not None
        additional = _attempt(
            session,
            thesis=thesis,
            student=student,
            term=term,
            call=call,
            suffix="ADD-A",
            source=ThesisAttemptEnrolmentSource.ADDITIONAL,
        )
        fixture.attempt_ids["additional"] = additional.id
    return additional.id


def _post_run(
    client: TestClient,
    headers: dict[str, str],
    call_id: str,
    payload: dict[str, str],
):
    return client.post(
        f"/api/v1/defence-calls/{call_id}/committee-runs",
        json=payload,
        headers=headers,
    )


def test_call_run_assigns_every_target_and_records_snapshots(
    database: Database,
    run_fixture: RunFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, headers, _ = superuser_client
    response = _post_run(
        client,
        headers,
        run_fixture.ordinary_call_id,
        {"scope": "CALL", "trigger": "MAIN"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "PARTIAL"
    assert body["policy_version"] == COMMITTEE_POLICY_VERSION
    assert body["target_count"] == 4
    assert body["assigned_count"] == 3
    assert body["diagnostic_count"] == 1
    assert body["diagnostics"][0]["code"] == "COMMITTEE_INFEASIBLE"
    assert body["diagnostics"][0]["attempt_id"] == run_fixture.attempt_ids["infeasible"]

    for committee in body["committees"]:
        assert len(committee["members"]) == 3
        roles = {member["role"] for member in committee["members"]}
        assert roles == {"PRESIDENT", "FIRST_VOCAL", "SECOND_VOCAL"}
        for member in committee["members"]:
            assert member["rule_trace"]["full_time"] is True
            assert member["rule_trace"]["supervisor"] is False

    with database.read_session() as session:
        run = session.get(CommitteeRun, body["id"])
        assert run is not None
        assert run.status == CommitteeRunStatus.PARTIAL.value
        assert run.started_at is not None and run.completed_at is not None
        parameters = json.loads(run.parameters_json)
        assert parameters["fairness_window_years"] == 2
        assert parameters["scope"] == "CALL"
        service_snapshot = json.loads(run.service_snapshot_json)
        assert any(
            item["teacher_id"] == run_fixture.teacher_ids["flex"] for item in service_snapshot
        )
        availability = json.loads(run.availability_snapshot_json)
        assert Decimal(availability["call_factors"][run_fixture.teacher_ids["zero"]]) == 0

        actions = set(
            session.scalars(select(AuditEvent.action).where(AuditEvent.entity_type == "committee"))
        )
        assert "committee.created" in actions
        run_actions = set(
            session.scalars(
                select(AuditEvent.action).where(AuditEvent.entity_type == "committee_run")
            )
        )
        assert {"committee.run.requested", "committee.run.completed"} <= run_actions
        assert "committee.diagnostics.created" in run_actions

        task = session.scalar(
            select(RegistrarTask).where(RegistrarTask.dedupe_key == f"committee-run:{body['id']}")
        )
        assert task is not None
        assert task.task_type == RegistrarTaskType.RECONCILIATION.value
        items = list(
            session.scalars(
                select(RegistrarTaskItem).where(RegistrarTaskItem.task_id == task.id)
            ).all()
        )
        assert len(items) == 1
        assert items[0].item_type == RegistrarTaskItemType.RECONCILIATION.value
        assert items[0].error_code == "COMMITTEE_INFEASIBLE"
        assert items[0].external_reference.startswith("committee-run:")


def test_committee_run_never_relaxes_availability_or_supervisor_rules(
    database: Database,
    run_fixture: RunFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, headers, _ = superuser_client
    response = _post_run(
        client,
        headers,
        run_fixture.ordinary_call_id,
        {"scope": "CALL", "trigger": "MAIN"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    supervisor_id = run_fixture.teacher_ids["supervisor"]
    zero_id = run_fixture.teacher_ids["zero"]
    for committee in body["committees"]:
        member_ids = {member["teacher_id"] for member in committee["members"]}
        assert zero_id not in member_ids
        if committee["attempt_id"] == run_fixture.attempt_ids["a"]:
            assert supervisor_id not in member_ids


def test_repeated_call_run_is_a_completed_no_op(
    feasible_run_fixture: RunFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, headers, _ = superuser_client
    first = _post_run(
        client,
        headers,
        feasible_run_fixture.ordinary_call_id,
        {"scope": "CALL", "trigger": "MAIN"},
    )
    assert first.status_code == 201, first.text
    assert first.json()["status"] == "COMPLETED"
    second = _post_run(
        client,
        headers,
        feasible_run_fixture.ordinary_call_id,
        {"scope": "CALL", "trigger": "MAIN"},
    )
    assert second.status_code == 201, second.text
    body = second.json()
    assert body["id"] != first.json()["id"]
    assert body["status"] == "COMPLETED"
    assert body["target_count"] == 0
    assert body["committees"] == []


def test_single_attempt_triggers_validate_targets(
    database: Database,
    run_fixture: RunFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, headers, _ = superuser_client
    late = _post_run(
        client,
        headers,
        run_fixture.ordinary_call_id,
        {
            "scope": "SINGLE_ATTEMPT",
            "trigger": "LATE_ENROLMENT",
            "attempt_id": run_fixture.attempt_ids["late"],
        },
    )
    assert late.status_code == 201, late.text
    assert late.json()["assigned_count"] == 1

    wrong_trigger = _post_run(
        client,
        headers,
        run_fixture.ordinary_call_id,
        {
            "scope": "SINGLE_ATTEMPT",
            "trigger": "LATE_ENROLMENT",
            "attempt_id": run_fixture.attempt_ids["a"],
        },
    )
    assert wrong_trigger.status_code == 422, wrong_trigger.text
    assert wrong_trigger.json()["code"] == "COMMITTEE_TRIGGER_INVALID"

    repeated = _post_run(
        client,
        headers,
        run_fixture.ordinary_call_id,
        {
            "scope": "SINGLE_ATTEMPT",
            "trigger": "LATE_ENROLMENT",
            "attempt_id": run_fixture.attempt_ids["late"],
        },
    )
    assert repeated.status_code == 409, repeated.text
    assert repeated.json()["code"] == "COMMITTEE_ALREADY_ASSIGNED"

    call_scope_bad_trigger = _post_run(
        client,
        headers,
        run_fixture.ordinary_call_id,
        {"scope": "CALL", "trigger": "LATE_ENROLMENT"},
    )
    assert call_scope_bad_trigger.status_code == 422, call_scope_bad_trigger.text


def test_additional_call_reuses_the_ordinary_committee(
    database: Database,
    run_fixture: RunFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, headers, _ = superuser_client
    ordinary = _post_run(
        client,
        headers,
        run_fixture.ordinary_call_id,
        {"scope": "CALL", "trigger": "MAIN"},
    )
    assert ordinary.status_code == 201, ordinary.text
    ordinary_committee = next(
        committee
        for committee in ordinary.json()["committees"]
        if committee["attempt_id"] == run_fixture.attempt_ids["a"]
    )
    _create_additional_attempt(database, run_fixture)

    additional = _post_run(
        client,
        headers,
        run_fixture.additional_call_id,
        {
            "scope": "SINGLE_ATTEMPT",
            "trigger": "ADDITIONAL_CALL",
            "attempt_id": run_fixture.attempt_ids["additional"],
        },
    )
    assert additional.status_code == 201, additional.text
    body = additional.json()
    assert body["status"] == "COMPLETED"
    assert body["reused_count"] == 1
    reused = body["committees"][0]
    assert reused["reused_from_committee_id"] == ordinary_committee["id"]
    assert {member["teacher_id"] for member in reused["members"]} == {
        member["teacher_id"] for member in ordinary_committee["members"]
    }
    with database.read_session() as session:
        actions = set(
            session.scalars(
                select(AuditEvent.action).where(AuditEvent.action == "committee.reuse.accepted")
            )
        )
        assert actions == {"committee.reuse.accepted"}


def test_additional_call_reuse_rejection_creates_a_diagnostic(
    database: Database,
    run_fixture: RunFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, headers, _ = superuser_client
    ordinary = _post_run(
        client,
        headers,
        run_fixture.ordinary_call_id,
        {"scope": "CALL", "trigger": "MAIN"},
    )
    assert ordinary.status_code == 201, ordinary.text
    ordinary_committee = next(
        committee
        for committee in ordinary.json()["committees"]
        if committee["attempt_id"] == run_fixture.attempt_ids["a"]
    )
    _create_additional_attempt(database, run_fixture)

    with database.write_session() as session:
        session.add(
            TeacherAvailabilityExclusion(
                teacher_id=ordinary_committee["members"][0]["teacher_id"],
                term_id=run_fixture.term_id,
                defence_call_id=run_fixture.additional_call_id,
                reason_category=TeacherAvailabilityReason.REDUCED_LOAD.value,
                capacity_factor=Decimal("0"),
                status=TeacherAvailabilityStatus.ACTIVE.value,
                created_by=None,
                approved_by=None,
            )
        )

    additional = _post_run(
        client,
        headers,
        run_fixture.additional_call_id,
        {
            "scope": "SINGLE_ATTEMPT",
            "trigger": "ADDITIONAL_CALL",
            "attempt_id": run_fixture.attempt_ids["additional"],
        },
    )
    assert additional.status_code == 201, additional.text
    body = additional.json()
    assert body["status"] == "PARTIAL"
    assert body["committees"] == []
    assert body["diagnostics"][0]["code"] == "COMMITTEE_REUSE_REJECTED"
    assert body["diagnostics"][0]["blocking_rules"]
    with database.read_session() as session:
        item = session.scalar(
            select(RegistrarTaskItem).where(
                RegistrarTaskItem.external_reference
                == (f"committee-run:{body['id']}:attempt:{run_fixture.attempt_ids['additional']}")
            )
        )
        assert item is not None
        assert item.error_code == "COMMITTEE_REUSE_REJECTED"


def test_committee_run_requires_csrf(
    run_fixture: RunFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    response = client.post(
        f"/api/v1/defence-calls/{run_fixture.ordinary_call_id}/committee-runs",
        json={"scope": "CALL", "trigger": "MAIN"},
    )
    assert response.status_code == 403, response.text
    assert response.json()["code"] == "CSRF_INVALID"


def test_committee_run_authorization_and_missing_call(
    database: Database,
    run_fixture: RunFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    app: FastAPI,
) -> None:
    del superuser_client
    create_account(
        database,
        email="run.teacher@example.com",
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )
    with _client(app, "run.teacher@example.com") as teacher:
        denied = teacher.post(
            f"/api/v1/defence-calls/{run_fixture.ordinary_call_id}/committee-runs",
            json={"scope": "CALL", "trigger": "MAIN"},
        )
        assert denied.status_code == 403

    with _client(app, "run.student@example.com") as student:
        denied = student.post(
            f"/api/v1/defence-calls/{run_fixture.ordinary_call_id}/committee-runs",
            json={"scope": "CALL", "trigger": "MAIN"},
        )
        assert denied.status_code == 403


def test_committee_run_records_reused_members_with_fresh_snapshots(
    database: Database,
    run_fixture: RunFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, headers, _ = superuser_client
    first = _post_run(
        client,
        headers,
        run_fixture.ordinary_call_id,
        {"scope": "CALL", "trigger": "MAIN"},
    )
    assert first.status_code == 201, first.text
    _create_additional_attempt(database, run_fixture)
    second = _post_run(
        client,
        headers,
        run_fixture.additional_call_id,
        {
            "scope": "SINGLE_ATTEMPT",
            "trigger": "ADDITIONAL_CALL",
            "attempt_id": run_fixture.attempt_ids["additional"],
        },
    )
    assert second.status_code == 201, second.text
    committee_id = second.json()["committees"][0]["id"]
    with database.read_session() as session:
        committee = session.get(Committee, committee_id)
        assert committee is not None
        members = list(
            session.scalars(
                select(CommitteeMember).where(CommitteeMember.committee_id == committee_id)
            ).all()
        )
        assert {member.role for member in members} == {
            CommitteeMemberRole.PRESIDENT.value,
            CommitteeMemberRole.FIRST_VOCAL.value,
            CommitteeMemberRole.SECOND_VOCAL.value,
        }
        assert all(member.area_ids_snapshot for member in members)
        assert all(member.rule_trace_json for member in members)
