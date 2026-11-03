"""API tests for topic lifecycle and confidentiality."""

from __future__ import annotations

from typing import cast

from fastapi.testclient import TestClient

from backend.modules.identity.roles import Role
from backend.modules.people.models import Student, Teacher, TeacherDegree
from backend.platform.db import Database
from backend.shared.domain import RecordStatus
from tests.support import create_account


def login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


def _create_reference_data(client: TestClient, headers: dict[str, str]) -> tuple[str, str]:
    degree = client.post(
        "/api/v1/degrees",
        json={
            "code": "TOPIC-DEG",
            "name": "Topic degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
        headers=headers,
    )
    assert degree.status_code == 201, degree.text
    area = client.post(
        "/api/v1/knowledge-areas",
        json={"code": "TOPIC-AREA", "name": "Topic area"},
        headers=headers,
    )
    assert area.status_code == 201, area.text
    return cast(str, degree.json()["id"]), cast(str, area.json()["id"])


def test_topic_lifecycle_and_confidentiality(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_id, area_id = _create_reference_data(admin, headers)
    teacher_email = "topic.owner@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-Topic-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
    vice_email = "topic.vice@example.com"
    create_account(
        database,
        email=vice_email,
        password="Vice-Topic-2026!Aa",
        roles=(Role.VICEDEAN,),
    )

    teacher = TestClient(admin.app)
    with teacher:
        login(teacher, teacher_email, "Teacher-Topic-2026!Aa")
        payload = {
            "title": "A topic",
            "abstract": "A topic abstract.",
            "modality": "A",
            "main_area_id": area_id,
            "degree_ids": [degree_id],
        }
        created = teacher.post("/api/v1/topics", json=payload, headers=csrf(teacher))
        assert created.status_code == 201, created.text
        topic = cast(dict[str, object], created.json())
        topic_id = cast(str, topic["id"])
        assert topic["status"] == "DRAFT"

        opened = teacher.post(
            f"/api/v1/topics/{topic_id}/open",
            headers=csrf(teacher),
        )
        assert opened.status_code == 200, opened.text
        assert opened.json()["status"] == "OPEN"

        confidential = teacher.post(
            f"/api/v1/topics/{topic_id}/confidentiality-requests",
            headers=csrf(teacher),
            json={
                "reason": "CONFIDENTIAL_INDUSTRY_CONTRACT",
                "justification": "The contract requires restricted access.",
            },
        )
        assert confidential.status_code == 409

        second = teacher.post("/api/v1/topics", json=payload, headers=csrf(teacher))
        assert second.status_code == 201, second.text
        second_id = cast(str, second.json()["id"])
        pending = teacher.post(
            f"/api/v1/topics/{second_id}/confidentiality-requests",
            headers=csrf(teacher),
            json={
                "reason": "CONFIDENTIAL_INDUSTRY_CONTRACT",
                "justification": "The contract requires restricted access.",
            },
        )
        assert pending.status_code == 201, pending.text
        assert pending.json()["status"] == "CONFIDENTIALITY_APPROVAL"

    vice = TestClient(admin.app)
    with vice:
        login(vice, vice_email, "Vice-Topic-2026!Aa")
        queue = vice.get(
            "/api/v1/confidentiality-requests",
            params={"status": "PENDING"},
        )
        assert queue.status_code == 200, queue.text
        request_id = cast(str, queue.json()["items"][0]["id"])
        decided = vice.post(
            f"/api/v1/confidentiality-requests/{request_id}/decide",
            headers=csrf(vice),
            json={
                "decision": "APPROVED",
                "version": queue.json()["items"][0]["version"],
            },
        )
        assert decided.status_code == 200, decided.text
        assert decided.json()["status"] == "OPEN"
        assert decided.json()["confidentiality"]["status"] == "APPROVED"
        assert decided.json()["confidentiality"]["window_months"] == 24

    with database.read_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        assert teacher.status == RecordStatus.ACTIVE.value


def test_student_request_acceptance_creates_draft_thesis(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_id, area_id = _create_reference_data(admin, headers)
    teacher_email = "request.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-Request-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
    student_email = "request.student@example.com"
    create_account(
        database,
        email=student_email,
        password="Student-Request-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        student.degree_id = degree_id

    teacher_client = TestClient(admin.app)
    with teacher_client:
        login(teacher_client, teacher_email, "Teacher-Request-2026!Aa")
        created = teacher_client.post(
            "/api/v1/topics",
            headers=csrf(teacher_client),
            json={
                "title": "Requestable topic",
                "abstract": "A requestable topic.",
                "modality": "A",
                "main_area_id": area_id,
                "degree_ids": [degree_id],
            },
        )
        assert created.status_code == 201, created.text
        topic_id = created.json()["id"]
        opened = teacher_client.post(
            f"/api/v1/topics/{topic_id}/open",
            headers=csrf(teacher_client),
        )
        assert opened.status_code == 200, opened.text

    student_client = TestClient(admin.app)
    with student_client:
        login(student_client, student_email, "Student-Request-2026!Aa")
        catalogue = student_client.get("/api/v1/topics")
        assert catalogue.status_code == 200, catalogue.text
        assert catalogue.json()["total"] == 1
        requested = student_client.post(
            f"/api/v1/topics/{topic_id}/requests",
            headers=csrf(student_client),
        )
        assert requested.status_code == 201, requested.text
        request_id = requested.json()["id"]

    with teacher_client:
        inbox = teacher_client.get(
            "/api/v1/topic-requests",
            params={"topic_id": topic_id},
        )
        assert inbox.status_code == 200, inbox.text
        assert inbox.json()["items"][0]["student_name"]
        accepted = teacher_client.post(
            f"/api/v1/topic-requests/{request_id}/accept",
            headers=csrf(teacher_client),
        )
        assert accepted.status_code == 200, accepted.text
        thesis = accepted.json()
        assert thesis["status"] == "DRAFT"
        assert thesis["source_topic_id"] == topic_id
        assert thesis["credits"] == 12
        assert thesis["supervisors"][0]["role"] == "ADVISOR"
        assert thesis["agreement"]["student_accepted_at"] is None
        thesis_id = thesis["id"]

    with student_client:
        login(student_client, student_email, "Student-Request-2026!Aa")
        student_acceptance = student_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(student_client),
        )
        assert student_acceptance.status_code == 200, student_acceptance.text
        assert student_acceptance.json()["status"] == "DRAFT"
        assert student_acceptance.json()["agreement"]["student_accepted_at"]
        assert student_acceptance.json()["agreement"]["student_accepted_thesis_version"] == 1
        withdrawn = student_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/withdraw",
            headers=csrf(student_client),
        )
        assert withdrawn.status_code == 200, withdrawn.text
        assert withdrawn.json()["agreement"]["student_accepted_at"] is None
        reaccepted = student_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(student_client),
        )
        assert reaccepted.status_code == 200, reaccepted.text

    with teacher_client:
        teacher_acceptance = teacher_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(teacher_client),
        )
        assert teacher_acceptance.status_code == 200, teacher_acceptance.text
        assert teacher_acceptance.json()["status"] == "AGREED"
        assert teacher_acceptance.json()["agreement"]["approver_accepted_at"]
