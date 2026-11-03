"""API tests for topic lifecycle and confidentiality."""

from __future__ import annotations

from typing import cast

from fastapi.testclient import TestClient

from backend.modules.identity.roles import Role
from backend.modules.people.models import Teacher, TeacherDegree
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
