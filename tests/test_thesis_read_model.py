"""Thesis read model: enrolment, committee, and defence visibility."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.platform.db import Database
from backend.shared.domain import DefenceAppointmentState
from tests.support import count_selects
from tests.test_committees import (
    MEMBER_EMAIL,
    STUDENT_EMAIL,
    CommitteeFixture,
    _client,
    _seed,
)
from tests.test_scheduling import _add_scheduling_resources, _create_appointment


def _seed_appointment(
    database: Database,
    state: DefenceAppointmentState,
) -> CommitteeFixture:
    fixture = _seed(database)
    scheduling = _add_scheduling_resources(database, fixture)
    _create_appointment(database, scheduling, state=state)
    return fixture


def _thesis_payload(client: TestClient, thesis_id: str) -> dict:
    response = client.get(f"/api/v1/theses/{thesis_id}")
    assert response.status_code == 200, response.text
    return response.json()


def test_thesis_read_exposes_enrolment_committee_and_confirmed_defence(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del superuser_client
    fixture = _seed_appointment(database, DefenceAppointmentState.CONFIRMED)

    with _client(app, STUDENT_EMAIL) as student:
        body = _thesis_payload(student, fixture.thesis_id)

    assert body["visible_state"] == "SUBMISSION_PENDING"
    assert body["enrolment"]["call_code"] == "COM-ORD"
    assert body["enrolment"]["call_name"] == "Committee call COM-ORD"
    assert body["enrolment"]["call_kind"] == "ORDINARY"
    assert body["enrolment"]["source"] == "ORDINARY"
    assert body["enrolment"]["term_code"] == "COM-T1"
    assert body["enrolment"]["term_name"] == "Committee term COM-T1"
    assert body["enrolment"]["academic_year_code"] == "COM-2026"
    assert "status" not in body["enrolment"]
    assert body["committee"]["id"] == fixture.committee_id
    assert body["committee"]["status"] == "ACTIVE"
    assert [member["role"] for member in body["committee"]["members"]] == [
        "PRESIDENT",
        "FIRST_VOCAL",
        "SECOND_VOCAL",
    ]
    assert all(member["member_id"] for member in body["committee"]["members"])
    assert body["defence"]["state"] == "CONFIRMED"
    assert body["defence"]["room_code"] == "SCH-A"
    assert body["defence"]["room_name"] == "Scheduling room A"
    assert body["defence"]["call_code"] == "COM-ORD"
    assert body["defence"]["confirmed_at"] is not None


def test_thesis_read_query_counts_are_bounded(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del superuser_client
    fixture = _seed_appointment(database, DefenceAppointmentState.CONFIRMED)

    with _client(app, STUDENT_EMAIL) as student:
        with count_selects(app.state.database) as my_thesis_queries:
            response = student.get("/api/v1/my-thesis")
            assert response.status_code == 200, response.text
            assert response.json()["id"] == fixture.thesis_id
        with count_selects(app.state.database) as student_thesis_queries:
            _thesis_payload(student, fixture.thesis_id)
    with (
        _client(app, MEMBER_EMAIL) as teacher,
        count_selects(app.state.database) as teacher_thesis_queries,
    ):
        _thesis_payload(teacher, fixture.thesis_id)

    assert len(my_thesis_queries) <= 22
    assert len(student_thesis_queries) <= 22
    assert len(teacher_thesis_queries) <= 25


def test_student_does_not_see_provisional_defence_but_staff_does(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del superuser_client
    fixture = _seed_appointment(database, DefenceAppointmentState.PROVISIONAL)

    with _client(app, STUDENT_EMAIL) as student:
        student_body = _thesis_payload(student, fixture.thesis_id)
    with _client(app, MEMBER_EMAIL) as teacher:
        teacher_body = _thesis_payload(teacher, fixture.thesis_id)

    assert student_body["committee"] is not None
    assert student_body["defence"] is None
    assert teacher_body["defence"] is not None
    assert teacher_body["defence"]["state"] == "PROVISIONAL"
    assert teacher_body["defence"]["confirmed_at"] is None
