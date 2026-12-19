"""Student term-calendar projection and next-action tests."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.enrolment.models import (
    EligibilityDecision,
    TermEnrolment,
    ThesisAttempt,
)
from backend.modules.identity.roles import Role
from backend.modules.people.models import Person, Student, Teacher
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    EligibilityResult,
    EligibilitySource,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTopicStatus,
)
from backend.shared.time import utc_now
from tests.support import complete_mfa, create_account

STUDENT_EMAIL = "calendar.student@example.com"
STUDENT_PASSWORD = "Calendar-Student-2026!Aa"


def _login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text
    if response.json().get("next_step") == "MFA_SETUP":
        complete_mfa(client)


def _iso(value: datetime) -> str:
    return value.isoformat()


def _student_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    create_account(
        database,
        email=STUDENT_EMAIL,
        password=STUDENT_PASSWORD,
        roles=(Role.STUDENT,),
    )
    with TestClient(app) as client:
        _login(client, STUDENT_EMAIL, STUDENT_PASSWORD)
        yield client


@pytest.fixture
def student_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    yield from _student_client(app, database)


def _calendar_setup(
    admin: TestClient,
    headers: dict[str, str],
    database: Database,
    *,
    inscription_deadline: datetime,
    ordinary_submission_deadline: datetime,
    additional_opens_at: datetime,
    additional_closes_at: datetime,
    additional_submission_deadline: datetime,
) -> tuple[str, str, str, str]:
    degree = admin.post(
        "/api/v1/degrees",
        headers=headers,
        json={
            "code": "CAL-DEG",
            "name": "Calendar degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    assert degree.status_code == 201, degree.text
    area = admin.post(
        "/api/v1/knowledge-areas",
        headers=headers,
        json={"code": "CAL-AREA", "name": "Calendar area"},
    )
    assert area.status_code == 201, area.text
    year = admin.post(
        "/api/v1/academic-years",
        headers=headers,
        json={
            "code": "CAL-YEAR",
            "name": "Calendar year",
            "starts_on": (date.today() - timedelta(days=120)).isoformat(),
            "ends_on": (date.today() + timedelta(days=400)).isoformat(),
        },
    )
    assert year.status_code == 201, year.text
    term = admin.post(
        "/api/v1/terms",
        headers=headers,
        json={
            "academic_year_id": year.json()["id"],
            "code": "CAL-T1",
            "name": "Calendar term",
            "sequence": 1,
            "starts_on": (date.today() - timedelta(days=90)).isoformat(),
            "ends_on": (date.today() + timedelta(days=180)).isoformat(),
            "inscription_deadline": _iso(inscription_deadline),
            "enrolment_opens_at": _iso(utc_now() - timedelta(days=10)),
            "enrolment_closes_at": _iso(utc_now() + timedelta(days=10)),
        },
    )
    assert term.status_code == 201, term.text
    ordinary_closes = min(
        utc_now() + timedelta(days=10),
        ordinary_submission_deadline - timedelta(days=1),
    )
    ordinary = admin.post(
        "/api/v1/defence-calls",
        headers=headers,
        json={
            "term_id": term.json()["id"],
            "code": "CAL-ORD",
            "name": "Ordinary call",
            "kind": "ORDINARY",
            "submission_deadline": _iso(ordinary_submission_deadline),
            "enrolment_opens_at": _iso(inscription_deadline),
            "enrolment_closes_at": _iso(ordinary_closes),
            "defence_starts_on": (date.today() + timedelta(days=40)).isoformat(),
            "defence_ends_on": (date.today() + timedelta(days=50)).isoformat(),
        },
    )
    assert ordinary.status_code == 201, ordinary.text
    additional = admin.post(
        "/api/v1/defence-calls",
        headers=headers,
        json={
            "term_id": term.json()["id"],
            "code": "CAL-ADD",
            "name": "Additional call",
            "kind": "ADDITIONAL",
            "submission_deadline": _iso(additional_submission_deadline),
            "enrolment_opens_at": _iso(additional_opens_at),
            "enrolment_closes_at": _iso(additional_closes_at),
            "defence_starts_on": (date.today() + timedelta(days=60)).isoformat(),
            "defence_ends_on": (date.today() + timedelta(days=70)).isoformat(),
        },
    )
    assert additional.status_code == 201, additional.text
    teacher = admin.post(
        "/api/v1/teachers",
        headers=headers,
        json={
            "first_name": "Calendar",
            "last_name": "Teacher",
            "email": "calendar.teacher@example.com",
        },
    )
    assert teacher.status_code == 201, teacher.text

    create_account(
        database,
        email=STUDENT_EMAIL,
        password=STUDENT_PASSWORD,
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        student = session.scalar(select(Student).where(Student.person.has(email=STUDENT_EMAIL)))
        assert student is not None
        student.degree_id = degree.json()["id"]
        student.registrar_user_id = "CAL-REG-1"
        owner_id = session.scalar(
            select(Teacher.id)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == "calendar.teacher@example.com")
        )
        assert owner_id is not None
        topic = ThesisTopic(
            owner_teacher_id=owner_id,
            title="Calendar thesis",
            abstract="Calendar thesis abstract.",
            modality="A",
            main_area_id=area.json()["id"],
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        session.add(topic)
        session.flush()
        thesis = Thesis(
            student_id=student.id,
            source_topic_id=topic.id,
            degree_id=degree.json()["id"],
            title=topic.title,
            abstract=topic.abstract,
            modality="A",
            main_area_id=area.json()["id"],
            credits=12,
            registrar_reference="CAL-THESIS-1",
            status=ThesisStatus.INSCRIBED.value,
        )
        session.add(thesis)
        session.flush()
        session.add(
            ThesisDegree(
                thesis_id=thesis.id,
                degree_id=degree.json()["id"],
                kind=ThesisDegreeKind.PRIMARY.value,
                code="CAL-DEG",
                name="Calendar degree",
                level="UNDERGRADUATE",
                tfe_credits=12,
            )
        )
        task = RegistrarTask(
            task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
            status=RegistrarTaskStatus.COMPLETED.value,
            thesis_id=thesis.id,
            student_name=student.person.display_name,
            degree_codes="CAL-DEG",
            title=thesis.title,
            modality=thesis.modality,
            credits=thesis.credits,
            approver_name="Calendar Teacher",
            dedupe_key="calendar-setup-task",
        )
        session.add(task)
        session.flush()
        event = RegistrarEvent(
            task_id=task.id,
            thesis_id=thesis.id,
            student_id=student.id,
            event_type=RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
            status=RegistrarEventStatus.APPLIED.value,
            external_reference="CAL-INSC-1",
            academic_year_id=year.json()["id"],
            dedupe_key="calendar-setup-inscription",
            applied_at=utc_now(),
        )
        session.add(event)
        thesis_id = thesis.id
        student_id = student.id
        term_id = term.json()["id"]
        ordinary_id = ordinary.json()["id"]
    return thesis_id, student_id, term_id, ordinary_id


def _official_decision(database: Database, thesis_id: str, student_id: str) -> None:
    with database.write_session() as session:
        session.add(
            EligibilityDecision(
                thesis_id=thesis_id,
                student_id=student_id,
                result=EligibilityResult.ELIGIBLE.value,
                source=EligibilitySource.REGISTRAR_RESULT.value,
                external_reference="CAL-ELIG-1",
                decided_at=utc_now(),
                student_visible=True,
            )
        )


def _ordinary_attempt(
    database: Database,
    thesis_id: str,
    student_id: str,
    term_id: str,
    call_id: str,
    *,
    additional_call_eligible_at: datetime | None = None,
    status: ThesisAttemptStatus = ThesisAttemptStatus.ENROLLED,
) -> None:
    with database.write_session() as session:
        enrolment = TermEnrolment(
            student_id=student_id,
            thesis_id=thesis_id,
            term_id=term_id,
            status=TermEnrolmentStatus.ACTIVE.value,
        )
        session.add(enrolment)
        session.flush()
        session.add(
            ThesisAttempt(
                term_enrolment_id=enrolment.id,
                thesis_id=thesis_id,
                student_id=student_id,
                term_id=term_id,
                call_id=call_id,
                status=status.value,
                enrolment_source=ThesisAttemptEnrolmentSource.ORDINARY.value,
                enrolment_confirmed_at=utc_now(),
                registrar_event_id=session.scalar(select(RegistrarEvent.id)),
                additional_call_eligible_at=additional_call_eligible_at,
            )
        )


def test_calendar_without_known_term_is_to_be_confirmed(student_client: TestClient) -> None:
    response = student_client.get("/api/v1/me/term-calendar")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["next_action"] == "TO_BE_CONFIRMED"
    assert body["term_id"] is None
    assert body["calls"] == []
    assert body["timezone"] == "Europe/Andorra"


def test_calendar_uses_official_decision_and_hides_additional_call(
    student_client: TestClient,
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    now = utc_now()
    thesis_id, student_id, term_id, _ = _calendar_setup(
        admin,
        headers,
        database,
        inscription_deadline=now - timedelta(days=20),
        ordinary_submission_deadline=now + timedelta(days=20),
        additional_opens_at=now + timedelta(days=21),
        additional_closes_at=now + timedelta(days=25),
        additional_submission_deadline=now + timedelta(days=30),
    )
    _official_decision(database, thesis_id, student_id)

    response = student_client.get("/api/v1/me/term-calendar")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["next_action"] == "ENROL"
    assert body["term_id"] == term_id
    assert body["thesis_id"] == thesis_id
    assert [call["kind"] for call in body["calls"]] == ["ORDINARY"]
    assert body["calls"][0]["is_current"] is True
    assert body["current_call_id"] == body["calls"][0]["call_id"]


def test_calendar_shows_additional_call_after_deadline_for_ordinary_attempt(
    student_client: TestClient,
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    now = utc_now()
    deadline = now - timedelta(days=1)
    thesis_id, student_id, term_id, ordinary_id = _calendar_setup(
        admin,
        headers,
        database,
        inscription_deadline=now - timedelta(days=40),
        ordinary_submission_deadline=deadline,
        additional_opens_at=now + timedelta(days=1),
        additional_closes_at=now + timedelta(days=5),
        additional_submission_deadline=now + timedelta(days=10),
    )
    _ordinary_attempt(
        database,
        thesis_id,
        student_id,
        term_id,
        ordinary_id,
        additional_call_eligible_at=deadline,
    )

    response = student_client.get("/api/v1/me/term-calendar")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["next_action"] == "ENROLLED"
    assert [call["kind"] for call in body["calls"]] == ["ORDINARY", "ADDITIONAL"]
    assert body["current_call_id"] == ordinary_id


def test_calendar_hides_additional_call_without_eligibility_flag(
    student_client: TestClient,
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    now = utc_now()
    thesis_id, student_id, term_id, ordinary_id = _calendar_setup(
        admin,
        headers,
        database,
        inscription_deadline=now - timedelta(days=40),
        ordinary_submission_deadline=now - timedelta(days=1),
        additional_opens_at=now + timedelta(days=1),
        additional_closes_at=now + timedelta(days=5),
        additional_submission_deadline=now + timedelta(days=10),
    )
    _ordinary_attempt(database, thesis_id, student_id, term_id, ordinary_id)

    response = student_client.get("/api/v1/me/term-calendar")
    assert response.status_code == 200, response.text
    body = response.json()
    assert [call["kind"] for call in body["calls"]] == ["ORDINARY"]


def test_calendar_keeps_existing_flag_visible_for_cancelled_attempt(
    student_client: TestClient,
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    now = utc_now()
    deadline = now - timedelta(days=1)
    thesis_id, student_id, term_id, ordinary_id = _calendar_setup(
        admin,
        headers,
        database,
        inscription_deadline=now - timedelta(days=40),
        ordinary_submission_deadline=deadline,
        additional_opens_at=now + timedelta(days=1),
        additional_closes_at=now + timedelta(days=5),
        additional_submission_deadline=now + timedelta(days=10),
    )
    _ordinary_attempt(
        database,
        thesis_id,
        student_id,
        term_id,
        ordinary_id,
        additional_call_eligible_at=deadline,
        status=ThesisAttemptStatus.CANCELLED,
    )

    response = student_client.get("/api/v1/me/term-calendar")
    assert response.status_code == 200, response.text
    body = response.json()
    assert [call["kind"] for call in body["calls"]] == ["ORDINARY", "ADDITIONAL"]


def test_calendar_past_inscription_deadline_requires_registrar(
    student_client: TestClient,
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    now = utc_now()
    _calendar_setup(
        admin,
        headers,
        database,
        inscription_deadline=now - timedelta(days=2),
        ordinary_submission_deadline=now + timedelta(days=20),
        additional_opens_at=now + timedelta(days=21),
        additional_closes_at=now + timedelta(days=25),
        additional_submission_deadline=now + timedelta(days=30),
    )

    response = student_client.get("/api/v1/me/term-calendar")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["next_action"] == "CONTACT_REGISTRAR"
    assert body["calls"][0]["kind"] == "ORDINARY"
