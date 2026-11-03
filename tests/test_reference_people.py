"""Reference-data, people, authorization, and audit tests for WP4."""

from __future__ import annotations

from collections.abc import Iterator
from typing import cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.audit.models import AuditEvent
from backend.modules.identity.models import User, UserStatus
from backend.modules.identity.roles import Role
from backend.modules.people.models import ExternalPerson, Person, Staff, Student, Teacher
from backend.platform.db import Database
from tests.support import complete_mfa
from tests.support import create_account as create_profile_account

CLERK_PASSWORD = "Clerk-Horse-Battery-11"
TEACHER_PASSWORD = "Plain-Horse-Battery-12"


def create_account(
    database: Database,
    *,
    email: str,
    password: str,
    roles: tuple[Role, ...],
    status: UserStatus = UserStatus.ACTIVE,
) -> str:
    return create_profile_account(
        database,
        email=email,
        password=password,
        roles=roles,
        status=status,
    )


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


@pytest.fixture
def clerk_client(
    app: FastAPI,
    database: Database,
) -> Iterator[TestClient]:
    create_account(
        database,
        email="clerk@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )
    with TestClient(app) as client:
        login(client, "clerk@example.com", CLERK_PASSWORD)
        yield client


@pytest.fixture
def plain_client(
    app: FastAPI,
    database: Database,
) -> Iterator[TestClient]:
    create_account(
        database,
        email="teacher@example.com",
        password=TEACHER_PASSWORD,
        roles=(Role.TEACHER,),
    )
    with TestClient(app) as client:
        login(client, "teacher@example.com", TEACHER_PASSWORD)
        yield client


def create_year(client: TestClient, *, code: str = "2026-2027") -> dict[str, object]:
    response = client.post(
        "/api/v1/academic-years",
        json={
            "code": code,
            "name": f"Academic year {code}",
            "starts_on": "2026-09-01",
            "ends_on": "2027-08-31",
        },
        headers=csrf(client),
    )
    assert response.status_code == 201, response.text
    return cast(dict[str, object], response.json())


def create_term(
    client: TestClient,
    *,
    year_id: str,
    code: str = "T1",
    sequence: int = 1,
) -> dict[str, object]:
    response = client.post(
        "/api/v1/terms",
        json={
            "academic_year_id": year_id,
            "code": code,
            "name": f"Term {code}",
            "sequence": sequence,
            "starts_on": "2026-09-14",
            "ends_on": "2027-01-31",
            "inscription_deadline": "2026-11-30T23:59:00+00:00",
            "enrolment_opens_at": "2026-09-01T08:00:00+00:00",
            "enrolment_closes_at": "2026-09-30T23:59:00+00:00",
        },
        headers=csrf(client),
    )
    assert response.status_code == 201, response.text
    return cast(dict[str, object], response.json())


def create_degree(
    client: TestClient,
    *,
    code: str = "GINF",
    level: str = "UNDERGRADUATE",
    tfe_credits: int = 12,
) -> dict[str, object]:
    response = client.post(
        "/api/v1/degrees",
        json={
            "code": code,
            "name": f"Degree {code}",
            "level": level,
            "tfe_credits": tfe_credits,
        },
        headers=csrf(client),
    )
    assert response.status_code == 201, response.text
    return cast(dict[str, object], response.json())


def create_area(client: TestClient, *, code: str = "CS") -> dict[str, object]:
    response = client.post(
        "/api/v1/knowledge-areas",
        json={"code": code, "name": f"Area {code}", "description": "Test area"},
        headers=csrf(client),
    )
    assert response.status_code == 201, response.text
    return cast(dict[str, object], response.json())


def create_call(
    client: TestClient,
    *,
    term_id: str,
    code: str = "T1-ORD",
    kind: str = "ORDINARY",
) -> dict[str, object]:
    response = client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term_id,
            "code": code,
            "name": f"Call {code}",
            "kind": kind,
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-18",
        },
        headers=csrf(client),
    )
    assert response.status_code == 201, response.text
    return cast(dict[str, object], response.json())


def test_reference_data_crud_validation_disable_and_audit(clerk_client: TestClient) -> None:
    year = create_year(clerk_client)
    assert year["code"] == "2026-2027"
    assert year["status"] == "ACTIVE"
    assert year["version"] == 1

    duplicate = clerk_client.post(
        "/api/v1/academic-years",
        json={
            "code": "2026-2027",
            "name": "Duplicate",
            "starts_on": "2026-09-01",
            "ends_on": "2027-08-31",
        },
        headers=csrf(clerk_client),
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "CONFLICT"

    invalid = clerk_client.post(
        "/api/v1/academic-years",
        json={
            "code": "BAD-YEAR",
            "name": "Bad year",
            "starts_on": "2027-08-31",
            "ends_on": "2026-09-01",
        },
        headers=csrf(clerk_client),
    )
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "VALIDATION_ERROR"

    term = create_term(clerk_client, year_id=str(year["id"]))
    assert term["academic_year_id"] == year["id"]
    assert term["sequence"] == 1

    duplicate_term = clerk_client.post(
        "/api/v1/terms",
        json={
            "academic_year_id": year["id"],
            "code": "T1",
            "name": "Duplicate",
            "sequence": 2,
            "starts_on": "2026-09-14",
            "ends_on": "2027-01-31",
            "inscription_deadline": "2026-11-30T23:59:00+00:00",
            "enrolment_opens_at": "2026-09-01T08:00:00+00:00",
            "enrolment_closes_at": "2026-09-30T23:59:00+00:00",
        },
        headers=csrf(clerk_client),
    )
    assert duplicate_term.status_code == 409

    invalid_term = clerk_client.post(
        "/api/v1/terms",
        json={
            "academic_year_id": year["id"],
            "code": "T3",
            "name": "Outside",
            "sequence": 3,
            "starts_on": "2028-02-01",
            "ends_on": "2028-03-31",
            "inscription_deadline": "2028-02-15T23:59:00+00:00",
            "enrolment_opens_at": "2028-02-01T08:00:00+00:00",
            "enrolment_closes_at": "2028-02-10T23:59:00+00:00",
        },
        headers=csrf(clerk_client),
    )
    assert invalid_term.status_code == 422

    degree = create_degree(clerk_client)
    master = create_degree(clerk_client, code="MINF", level="MASTER")
    assert degree["level"] == "UNDERGRADUATE"
    assert master["level"] == "MASTER"

    area = create_area(clerk_client)
    assert area["code"] == "CS"

    call = create_call(clerk_client, term_id=str(term["id"]))
    assert call["kind"] == "ORDINARY"

    nested_calls = clerk_client.get(f"/api/v1/terms/{term['id']}/calls")
    assert nested_calls.status_code == 200
    assert nested_calls.json()["total"] == 1
    assert clerk_client.get("/api/v1/terms/missing/calls").status_code == 404

    second_ordinary = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-ORD-2",
            "name": "Second ordinary",
            "kind": "ORDINARY",
            "submission_deadline": "2026-11-20T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-18",
        },
        headers=csrf(clerk_client),
    )
    assert second_ordinary.status_code == 409

    bad_deadline = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-ADD",
            "name": "Late deadline",
            "kind": "ADDITIONAL",
            "submission_deadline": "2026-12-10T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-18",
        },
        headers=csrf(clerk_client),
    )
    assert bad_deadline.status_code == 422

    listed = clerk_client.get("/api/v1/degrees")
    assert listed.status_code == 200
    assert listed.json()["total"] == 2

    updated = clerk_client.patch(
        f"/api/v1/academic-years/{year['id']}",
        json={"name": "Updated year", "status": "DISABLED", "version": 1},
        headers=csrf(clerk_client),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "DISABLED"
    assert updated.json()["version"] == 2

    stale = clerk_client.patch(
        f"/api/v1/academic-years/{year['id']}",
        json={"name": "Stale update", "version": 1},
        headers=csrf(clerk_client),
    )
    assert stale.status_code == 409
    assert stale.json()["code"] == "STALE_VERSION"

    with clerk_client.app.state.database.read_session() as session:
        actions = set(session.scalars(select(AuditEvent.action)).all())
    for action in (
        "reference.academic_year.created",
        "reference.term.created",
        "reference.degree.created",
        "reference.knowledge_area.created",
        "reference.defence_call.created",
        "reference.academic_year.updated",
    ):
        assert action in actions


def test_double_degree_creation_credits_and_immutability(
    clerk_client: TestClient,
) -> None:
    first = create_degree(clerk_client, code="GINF", tfe_credits=12)
    second = create_degree(clerk_client, code="GADE", tfe_credits=18)

    response = clerk_client.post(
        "/api/v1/degrees",
        json={
            "code": "DGINF",
            "name": "Double degree GINF and GADE",
            "level": "UNDERGRADUATE",
            "kind": "DOUBLE",
            "base_degree_ids": [first["id"], second["id"]],
        },
        headers=csrf(clerk_client),
    )
    assert response.status_code == 201, response.text
    double = cast(dict[str, object], response.json())
    assert double["kind"] == "DOUBLE"
    assert double["tfe_credits"] == 30
    assert [item["id"] for item in double["base_degrees"]] == [
        first["id"],
        second["id"],
    ]

    invalid = clerk_client.post(
        "/api/v1/degrees",
        json={
            "code": "BADD",
            "name": "Invalid double degree",
            "level": "UNDERGRADUATE",
            "kind": "DOUBLE",
            "base_degree_ids": [first["id"]],
        },
        headers=csrf(clerk_client),
    )
    assert invalid.status_code == 422

    master = create_degree(
        clerk_client,
        code="MINF",
        level="MASTER",
        tfe_credits=15,
    )
    mixed_level = clerk_client.post(
        "/api/v1/degrees",
        json={
            "code": "MIXED",
            "name": "Mixed-level double degree",
            "level": "UNDERGRADUATE",
            "kind": "DOUBLE",
            "base_degree_ids": [first["id"], master["id"]],
        },
        headers=csrf(clerk_client),
    )
    assert mixed_level.status_code == 422

    credit_change = clerk_client.patch(
        f"/api/v1/degrees/{first['id']}",
        json={"tfe_credits": 15, "version": first["version"]},
        headers=csrf(clerk_client),
    )
    assert credit_change.status_code == 422

    level_change = clerk_client.patch(
        f"/api/v1/degrees/{first['id']}",
        json={"level": "MASTER", "version": first["version"]},
        headers=csrf(clerk_client),
    )
    assert level_change.status_code == 422

    double_credit_change = clerk_client.patch(
        f"/api/v1/degrees/{double['id']}",
        json={"tfe_credits": 35, "version": double["version"]},
        headers=csrf(clerk_client),
    )
    assert double_credit_change.status_code == 422


def test_people_crud_account_link_validation_and_audit(
    clerk_client: TestClient,
    database: Database,
) -> None:
    degree = create_degree(clerk_client)
    area = create_area(clerk_client)
    master = create_degree(clerk_client, code="MINF", level="MASTER")

    teacher_response = clerk_client.post(
        "/api/v1/teachers",
        json={
            "first_name": "Ada",
            "last_name": "Lovelace",
            "email": "ada@example.com",
            "full_time": True,
            "area_ids": [area["id"]],
            "degree_ids": [degree["id"], master["id"]],
        },
        headers=csrf(clerk_client),
    )
    assert teacher_response.status_code == 201, teacher_response.text
    teacher = teacher_response.json()
    assert teacher["area_ids"] == [area["id"]]
    assert sorted(teacher["degree_ids"]) == sorted([degree["id"], master["id"]])

    duplicate_teacher = clerk_client.post(
        "/api/v1/teachers",
        json={"first_name": "Ada", "last_name": "Again", "email": "ADA@example.com"},
        headers=csrf(clerk_client),
    )
    assert duplicate_teacher.status_code == 409

    missing = clerk_client.post(
        "/api/v1/students",
        json={"first_name": "Missing", "last_name": "Fields"},
        headers=csrf(clerk_client),
    )
    assert missing.status_code == 422

    student_response = clerk_client.post(
        "/api/v1/students",
        json={
            "first_name": "Grace",
            "last_name": "Hopper",
            "email": "grace@example.com",
            "id_card_number": "AD-2001",
            "registrar_user_id": "REG-2001",
            "degree_id": degree["id"],
        },
        headers=csrf(clerk_client),
    )
    assert student_response.status_code == 201, student_response.text
    student = student_response.json()

    external_response = clerk_client.post(
        "/api/v1/external-persons",
        json={
            "first_name": "Elena",
            "last_name": "Bosch",
            "email": "elena@example.com",
            "organisation": "External Labs",
        },
        headers=csrf(clerk_client),
    )
    assert external_response.status_code == 201, external_response.text
    external = external_response.json()
    assert "user_id" not in external

    with database.read_session() as session:
        account = session.scalar(
            select(User)
            .join(Person, Person.id == User.person_id)
            .where(Person.email == "ada@example.com")
        )
        assert account is not None
        account_id = account.id
    linked = clerk_client.patch(
        f"/api/v1/teachers/{teacher['id']}",
        json={"user_id": account_id, "version": 1},
        headers=csrf(clerk_client),
    )
    assert linked.status_code == 200, linked.text
    assert linked.json()["user_id"] == account_id

    wrong_email = clerk_client.patch(
        f"/api/v1/students/{student['id']}",
        json={"user_id": account_id, "version": 1},
        headers=csrf(clerk_client),
    )
    assert wrong_email.status_code == 422
    assert wrong_email.json()["code"] == "VALIDATION_ERROR"

    disabled_area = create_area(clerk_client, code="OLD")
    disable_area = clerk_client.patch(
        f"/api/v1/knowledge-areas/{disabled_area['id']}",
        json={"status": "DISABLED", "version": 1},
        headers=csrf(clerk_client),
    )
    assert disable_area.status_code == 200

    rejected_area = clerk_client.patch(
        f"/api/v1/teachers/{teacher['id']}",
        json={"area_ids": [disabled_area["id"]], "version": 2},
        headers=csrf(clerk_client),
    )
    assert rejected_area.status_code == 422

    with database.write_session() as session:
        ada = session.scalar(select(Person).where(Person.email == "ada@example.com"))
        assert ada is not None
        session.add(Staff(person_id=ada.id, status="ACTIVE"))

    updated_teacher = clerk_client.patch(
        f"/api/v1/teachers/{teacher['id']}",
        json={"full_time": False, "status": "DISABLED", "version": 2},
        headers=csrf(clerk_client),
    )
    assert updated_teacher.status_code == 200, updated_teacher.text
    assert updated_teacher.json()["full_time"] is False
    assert updated_teacher.json()["status"] == "DISABLED"

    listed_students = clerk_client.get("/api/v1/students")
    assert listed_students.status_code == 200
    assert listed_students.json()["total"] == 1
    assert listed_students.json()["items"][0]["registrar_user_id"] == "REG-2001"

    listed_teachers = clerk_client.get("/api/v1/teachers")
    assert listed_teachers.status_code == 200
    assert listed_teachers.json()["total"] == 1

    listed_external = clerk_client.get("/api/v1/external-persons")
    assert listed_external.status_code == 200
    assert listed_external.json()["total"] == 1

    with database.read_session() as session:
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert session.scalar(
            select(Student)
            .join(Person, Person.id == Student.person_id)
            .where(Person.email == "grace@example.com")
        )
        assert session.scalar(
            select(Teacher)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == "ada@example.com")
        )
        assert session.scalar(
            select(ExternalPerson)
            .join(Person, Person.id == ExternalPerson.person_id)
            .where(Person.email == "elena@example.com")
        )
    for action in (
        "people.teacher.created",
        "people.student.created",
        "people.external_person.created",
        "people.teacher.updated",
        "reference.knowledge_area.updated",
    ):
        assert action in actions


def test_reference_and_people_permissions(
    app: FastAPI,
    database: Database,
) -> None:
    create_account(
        database,
        email="clerk-admin@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )
    create_account(
        database,
        email="clerk@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_PLAIN,),
    )
    create_account(
        database,
        email="teacher@example.com",
        password=TEACHER_PASSWORD,
        roles=(Role.TEACHER,),
    )

    with TestClient(app) as admin_client:
        login(admin_client, "clerk-admin@example.com", CLERK_PASSWORD)
        create_degree(admin_client)
        create_area(admin_client)

    with TestClient(app) as clerk_client:
        login(clerk_client, "clerk@example.com", CLERK_PASSWORD)
        assert clerk_client.get("/api/v1/degrees").status_code == 200
        assert clerk_client.get("/api/v1/teachers").status_code == 200
        denied = clerk_client.post(
            "/api/v1/degrees",
            json={"code": "NOPE", "name": "No permission", "level": "MASTER", "tfe_credits": 12},
            headers=csrf(clerk_client),
        )
        assert denied.status_code == 403
        assert denied.json()["code"] == "NOT_AUTHORIZED"

    with TestClient(app) as teacher_client:
        login(teacher_client, "teacher@example.com", TEACHER_PASSWORD)
        assert teacher_client.get("/api/v1/degrees").status_code == 403
        assert teacher_client.get("/api/v1/students").status_code == 403

    with TestClient(app) as anonymous:
        assert anonymous.get("/api/v1/degrees").status_code == 401


def test_future_records_cannot_be_orphaned_by_parent_date_changes(
    clerk_client: TestClient,
) -> None:
    year = create_year(clerk_client, code="2027-2028")
    term = create_term(clerk_client, year_id=str(year["id"]))
    call = create_call(clerk_client, term_id=str(term["id"]))

    # The call belongs to the term, so shrinking the term must be rejected.
    response = clerk_client.patch(
        f"/api/v1/terms/{term['id']}",
        json={"ends_on": "2026-10-31", "version": int(term["version"])},
        headers=csrf(clerk_client),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"

    # The year must also keep the term's enrolment window, even though the
    # window need not fall inside the term itself.
    response = clerk_client.patch(
        f"/api/v1/academic-years/{year['id']}",
        json={"starts_on": "2026-09-02", "version": int(year["version"])},
        headers=csrf(clerk_client),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"

    # The term belongs to the year, so shrinking the year must be rejected too.
    response = clerk_client.patch(
        f"/api/v1/academic-years/{year['id']}",
        json={"ends_on": "2026-12-31", "version": int(year["version"])},
        headers=csrf(clerk_client),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"

    assert call["term_id"] == term["id"]


def test_required_fields_cannot_be_blank_or_cleared(clerk_client: TestClient) -> None:
    blank = clerk_client.post(
        "/api/v1/academic-years",
        json={
            "code": "BLANK",
            "name": "   ",
            "starts_on": "2026-09-01",
            "ends_on": "2027-08-31",
        },
        headers=csrf(clerk_client),
    )
    assert blank.status_code == 422
    assert blank.json()["code"] == "VALIDATION_ERROR"

    year = create_year(clerk_client)
    cleared = clerk_client.patch(
        f"/api/v1/academic-years/{year['id']}",
        json={"name": None, "version": 1},
        headers=csrf(clerk_client),
    )
    assert cleared.status_code == 422

    teacher = clerk_client.post(
        "/api/v1/teachers",
        json={"first_name": "   ", "last_name": "Blank", "email": "blank@example.com"},
        headers=csrf(clerk_client),
    )
    assert teacher.status_code == 422

    valid_teacher = clerk_client.post(
        "/api/v1/teachers",
        json={"first_name": "Valid", "last_name": "Teacher", "email": "valid@example.com"},
        headers=csrf(clerk_client),
    )
    assert valid_teacher.status_code == 201
    cleared_teacher = clerk_client.patch(
        f"/api/v1/teachers/{valid_teacher.json()['id']}",
        json={"email": None, "version": 1},
        headers=csrf(clerk_client),
    )
    assert cleared_teacher.status_code == 422


def test_student_id_card_is_optional_and_not_unique(clerk_client: TestClient) -> None:
    degree = create_degree(clerk_client)
    payload = {
        "first_name": "Shared",
        "last_name": "Card",
        "email": "shared1@example.com",
        "id_card_number": "SAME-CARD",
        "registrar_user_id": "REG-SAME-1",
        "degree_id": degree["id"],
    }
    first = clerk_client.post(
        "/api/v1/students",
        json=payload,
        headers=csrf(clerk_client),
    )
    assert first.status_code == 201, first.text
    second = clerk_client.post(
        "/api/v1/students",
        json={
            **payload,
            "email": "shared2@example.com",
            "registrar_user_id": "REG-SAME-2",
        },
        headers=csrf(clerk_client),
    )
    assert second.status_code == 201, second.text

    without_card = clerk_client.post(
        "/api/v1/students",
        json={
            "first_name": "No",
            "last_name": "Card",
            "email": "nocard@example.com",
            "registrar_user_id": "REG-NO-CARD",
            "degree_id": degree["id"],
        },
        headers=csrf(clerk_client),
    )
    assert without_card.status_code == 201, without_card.text
    assert without_card.json()["id_card_number"] is None
