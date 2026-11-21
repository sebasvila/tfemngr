"""P2.1 slice 1: student academic state and teacher availability exclusions."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.audit.models import AuditEvent
from backend.modules.identity.roles import Role
from backend.modules.people.academic import capabilities_for_student
from backend.modules.people.models import Person, Student, Teacher
from backend.platform.db import Database
from tests.support import complete_mfa, create_account
from tests.test_reference_people import create_call, create_degree, create_term, create_year

CLERK_PASSWORD = "Clerk-Horse-Battery-21"
PLAIN_CLERK_PASSWORD = "Clerk-Horse-Battery-22"
STUDENT_PASSWORD = "Student-Horse-Battery-23"
TEACHER_PASSWORD = "Teacher-Horse-Battery-24"
OTHER_TEACHER_PASSWORD = "Teacher-Horse-Battery-25"


def login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text
    if response.json().get("next_step") == "MFA_SETUP":
        complete_mfa(client)


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


def _client_for(
    app: FastAPI,
    database: Database,
    *,
    email: str,
    password: str,
    roles: tuple[Role, ...],
) -> Iterator[TestClient]:
    create_account(database, email=email, password=password, roles=roles)
    with TestClient(app) as client:
        login(client, email, password)
        yield client


@pytest.fixture
def clerk_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    yield from _client_for(
        app,
        database,
        email="clerk-state@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )


@pytest.fixture
def plain_clerk_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    yield from _client_for(
        app,
        database,
        email="plain-clerk@example.com",
        password=PLAIN_CLERK_PASSWORD,
        roles=(Role.CLERK_PLAIN,),
    )


@pytest.fixture
def student_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    yield from _client_for(
        app,
        database,
        email="student-state@example.com",
        password=STUDENT_PASSWORD,
        roles=(Role.STUDENT,),
    )


@pytest.fixture
def teacher_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    yield from _client_for(
        app,
        database,
        email="teacher-state@example.com",
        password=TEACHER_PASSWORD,
        roles=(Role.TEACHER,),
    )


@pytest.fixture
def other_teacher_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    yield from _client_for(
        app,
        database,
        email="other-teacher-state@example.com",
        password=OTHER_TEACHER_PASSWORD,
        roles=(Role.TEACHER,),
    )


def _student_for_email(database: Database, email: str) -> Student:
    with database.read_session() as session:
        row = session.scalar(select(Student).join(Person).where(Person.email == email))
        assert row is not None
        return row


def _teacher_for_email(database: Database, email: str) -> Teacher:
    with database.read_session() as session:
        row = session.scalar(select(Teacher).join(Person).where(Person.email == email))
        assert row is not None
        return row


def test_student_academic_state_update_self_read_and_audit(
    clerk_client: TestClient,
    student_client: TestClient,
    database: Database,
) -> None:
    student = _student_for_email(database, "student-state@example.com")

    read = clerk_client.get(f"/api/v1/students/{student.id}/academic-state")
    assert read.status_code == 200, read.text
    assert read.json()["state"] == "ENROLLED"
    assert read.json()["version"] == 1

    own = student_client.get("/api/v1/me/academic-state")
    assert own.status_code == 200, own.text
    assert own.json()["student_id"] == student.id
    assert own.json()["state"] == "ENROLLED"

    updated = clerk_client.put(
        f"/api/v1/students/{student.id}/academic-state",
        json={
            "state": "SUSPENDED",
            "reason": "Suspension recorded by the Registrar's Office.",
            "version": 1,
        },
        headers=csrf(clerk_client),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["state"] == "SUSPENDED"
    assert updated.json()["version"] == 2

    with database.read_session() as session:
        capabilities = capabilities_for_student(session, student.id)
    assert "request_topic" not in capabilities
    assert "be_inscribed" not in capabilities

    assert student_client.get("/api/v1/me/academic-state").json()["state"] == "SUSPENDED"

    stale = clerk_client.put(
        f"/api/v1/students/{student.id}/academic-state",
        json={"state": "ENROLLED", "reason": "Stale correction.", "version": 1},
        headers=csrf(clerk_client),
    )
    assert stale.status_code == 409
    assert stale.json()["code"] == "STALE_VERSION"

    forbidden = student_client.put(
        f"/api/v1/students/{student.id}/academic-state",
        json={"state": "ENROLLED", "reason": "Not allowed.", "version": 2},
        headers=csrf(student_client),
    )
    assert forbidden.status_code == 403

    with database.read_session() as session:
        actions = set(session.scalars(select(AuditEvent.action)).all())
    assert "people.student.academic_state.updated" in actions


def test_teacher_availability_privacy_scope_and_cancel(
    clerk_client: TestClient,
    plain_clerk_client: TestClient,
    teacher_client: TestClient,
    other_teacher_client: TestClient,
    database: Database,
) -> None:
    year = create_year(clerk_client)
    term = create_term(clerk_client, year_id=str(year["id"]))
    call = create_call(
        clerk_client,
        term_id=str(term["id"]),
        code="T1-ORD-AVAIL",
    )
    teacher = _teacher_for_email(database, "teacher-state@example.com")

    created = clerk_client.post(
        "/api/v1/teacher-availability-exclusions",
        json={
            "teacher_id": teacher.id,
            "term_id": term["id"],
            "defence_call_id": call["id"],
            "reason_category": "LEAVE",
            "private_note": "Medical leave; do not schedule.",
        },
        headers=csrf(clerk_client),
    )
    assert created.status_code == 201, created.text
    exclusion = created.json()
    assert exclusion["teacher_id"] == teacher.id
    assert exclusion["term_code"] == "T1"
    assert exclusion["defence_call_code"] == "T1-ORD-AVAIL"
    assert exclusion["capacity_factor"] == "0.00"
    assert exclusion["private_note"] == "Medical leave; do not schedule."

    plain_read = plain_clerk_client.get("/api/v1/teacher-availability-exclusions")
    assert plain_read.status_code == 200, plain_read.text
    assert plain_read.json()["items"][0]["private_note"] is None

    teacher_read = teacher_client.get("/api/v1/me/teacher-availability-exclusions")
    assert teacher_read.status_code == 200, teacher_read.text
    assert teacher_read.json()["items"][0]["private_note"] == "Medical leave; do not schedule."

    other_teacher_read = other_teacher_client.get(
        f"/api/v1/teacher-availability-exclusions/{exclusion['id']}"
    )
    assert other_teacher_read.status_code == 403

    teacher_write = teacher_client.post(
        "/api/v1/teacher-availability-exclusions",
        json={
            "teacher_id": teacher.id,
            "term_id": term["id"],
            "reason_category": "LEAVE",
        },
        headers=csrf(teacher_client),
    )
    assert teacher_write.status_code == 403

    cancel = clerk_client.patch(
        f"/api/v1/teacher-availability-exclusions/{exclusion['id']}",
        json={"status": "CANCELLED", "version": exclusion["version"]},
        headers=csrf(clerk_client),
    )
    assert cancel.status_code == 200, cancel.text
    current_only = teacher_client.get("/api/v1/me/teacher-availability-exclusions")
    assert current_only.status_code == 200, current_only.text
    assert current_only.json()["total"] == 0
    all_exclusions = teacher_client.get(
        "/api/v1/me/teacher-availability-exclusions",
        params={"current_only": False},
    )
    assert all_exclusions.status_code == 200, all_exclusions.text
    assert all_exclusions.json()["total"] >= 1
    assert cancel.json()["status"] == "CANCELLED"

    plain_cancel = plain_clerk_client.patch(
        f"/api/v1/teacher-availability-exclusions/{exclusion['id']}",
        json={"status": "ACTIVE", "version": cancel.json()["version"]},
        headers=csrf(plain_clerk_client),
    )
    assert plain_cancel.status_code == 403

    with database.read_session() as session:
        actions = set(session.scalars(select(AuditEvent.action)).all())
    assert "people.teacher_availability.created" in actions
    assert "people.teacher_availability.updated" in actions


def test_teacher_availability_rejects_call_from_another_term(
    clerk_client: TestClient,
) -> None:
    year = create_year(clerk_client)
    term = create_term(clerk_client, year_id=str(year["id"]))
    other_term = create_term(
        clerk_client,
        year_id=str(year["id"]),
        code="T2",
        sequence=2,
    )
    call = create_call(clerk_client, term_id=str(other_term["id"]), code="T2-ORD")

    teacher_response = clerk_client.post(
        "/api/v1/teachers",
        json={
            "first_name": "Scope",
            "last_name": "Teacher",
            "email": "scope-teacher@example.com",
        },
        headers=csrf(clerk_client),
    )
    assert teacher_response.status_code == 201, teacher_response.text
    teacher = teacher_response.json()

    response = clerk_client.post(
        "/api/v1/teacher-availability-exclusions",
        json={
            "teacher_id": teacher["id"],
            "term_id": term["id"],
            "defence_call_id": call["id"],
            "reason_category": "LEAVE",
        },
        headers=csrf(clerk_client),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_new_student_starts_enrolled(clerk_client: TestClient) -> None:
    degree = create_degree(clerk_client, code="GINF-STATE")
    created = clerk_client.post(
        "/api/v1/students",
        json={
            "first_name": "New",
            "last_name": "Student",
            "email": "new-state-student@example.com",
            "degree_id": degree["id"],
        },
        headers=csrf(clerk_client),
    )
    assert created.status_code == 201, created.text
    student = created.json()

    state = clerk_client.get(f"/api/v1/students/{student['id']}/academic-state")
    assert state.status_code == 200, state.text
    assert state.json()["state"] == "ENROLLED"


def test_teacher_availability_rejects_overlapping_periods(
    clerk_client: TestClient,
) -> None:
    year = create_year(clerk_client)
    term = create_term(clerk_client, year_id=str(year["id"]))
    other_term = create_term(
        clerk_client,
        year_id=str(year["id"]),
        code="T2",
        sequence=2,
    )
    ordinary = create_call(
        clerk_client,
        term_id=str(term["id"]),
        code="T1-ORD-OVERLAP",
    )
    additional = create_call(
        clerk_client,
        term_id=str(term["id"]),
        code="T1-ADD-OVERLAP",
        kind="ADDITIONAL",
    )
    disjoint_response = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-ADD-DISJOINT",
            "name": "Disjoint additional call",
            "kind": "ADDITIONAL",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-19",
            "defence_ends_on": "2026-12-24",
        },
        headers=csrf(clerk_client),
    )
    assert disjoint_response.status_code == 201, disjoint_response.text
    disjoint = disjoint_response.json()

    teacher_response = clerk_client.post(
        "/api/v1/teachers",
        json={
            "first_name": "Overlap",
            "last_name": "Teacher",
            "email": "overlap-teacher@example.com",
        },
        headers=csrf(clerk_client),
    )
    assert teacher_response.status_code == 201, teacher_response.text
    teacher = teacher_response.json()

    def create_exclusion(
        *,
        term_id: str,
        defence_call_id: str | None = None,
    ) -> object:
        return clerk_client.post(
            "/api/v1/teacher-availability-exclusions",
            json={
                "teacher_id": teacher["id"],
                "term_id": term_id,
                "defence_call_id": defence_call_id,
                "reason_category": "LEAVE",
            },
            headers=csrf(clerk_client),
        )

    whole_term = create_exclusion(term_id=str(term["id"]))
    assert whole_term.status_code == 201, whole_term.text
    overlap_whole = create_exclusion(
        term_id=str(term["id"]),
        defence_call_id=str(ordinary["id"]),
    )
    assert overlap_whole.status_code == 409
    assert overlap_whole.json()["code"] == "CONFLICT"

    cancelled = clerk_client.patch(
        f"/api/v1/teacher-availability-exclusions/{whole_term.json()['id']}",
        json={"status": "CANCELLED", "version": whole_term.json()["version"]},
        headers=csrf(clerk_client),
    )
    assert cancelled.status_code == 200, cancelled.text

    ordinary_exclusion = create_exclusion(
        term_id=str(term["id"]),
        defence_call_id=str(ordinary["id"]),
    )
    assert ordinary_exclusion.status_code == 201, ordinary_exclusion.text

    duplicate = create_exclusion(
        term_id=str(term["id"]),
        defence_call_id=str(ordinary["id"]),
    )
    assert duplicate.status_code == 409

    overlapping_call = create_exclusion(
        term_id=str(term["id"]),
        defence_call_id=str(additional["id"]),
    )
    assert overlapping_call.status_code == 409

    disjoint_call = create_exclusion(
        term_id=str(term["id"]),
        defence_call_id=str(disjoint["id"]),
    )
    assert disjoint_call.status_code == 201, disjoint_call.text

    whole_again = create_exclusion(term_id=str(term["id"]))
    assert whole_again.status_code == 409

    other_term_exclusion = create_exclusion(term_id=str(other_term["id"]))
    assert other_term_exclusion.status_code == 201, other_term_exclusion.text

    cancelled_ordinary = clerk_client.patch(
        f"/api/v1/teacher-availability-exclusions/{ordinary_exclusion.json()['id']}",
        json={
            "status": "CANCELLED",
            "version": ordinary_exclusion.json()["version"],
        },
        headers=csrf(clerk_client),
    )
    assert cancelled_ordinary.status_code == 200, cancelled_ordinary.text

    recreated = create_exclusion(
        term_id=str(term["id"]),
        defence_call_id=str(ordinary["id"]),
    )
    assert recreated.status_code == 201, recreated.text
