"""API tests for registrar inscription tasks and events."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.modules.identity.roles import Role
from backend.modules.people.models import Student, Teacher, TeacherDegree
from backend.modules.registrar.models import RegistrarTask
from backend.modules.theses.models import Thesis
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisStatus,
    ThesisTopicStatus,
)
from tests.support import create_account


def login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


def test_registrar_rejection_and_access(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree = admin.post(
        "/api/v1/degrees",
        headers=headers,
        json={
            "code": "REG-DEG",
            "name": "Registrar degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    assert degree.status_code == 201, degree.text
    area = admin.post(
        "/api/v1/knowledge-areas",
        headers=headers,
        json={"code": "REG-AREA", "name": "Registrar area"},
    )
    assert area.status_code == 201, area.text
    year = admin.post(
        "/api/v1/academic-years",
        headers=headers,
        json={
            "code": "REG-YEAR",
            "name": "Registrar year",
            "starts_on": "2026-09-01",
            "ends_on": "2027-08-31",
        },
    )
    assert year.status_code == 201, year.text
    degree_id = degree.json()["id"]
    area_id = area.json()["id"]
    year_id = year.json()["id"]

    teacher_email = "registrar.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-Registrar-2026!Aa",
        roles=(Role.TEACHER,),
    )
    student_email = "registrar.student@example.com"
    create_account(
        database,
        email=student_email,
        password="Student-Registrar-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        student.degree_id = degree_id
        student.registrar_user_id = "REG-STUDENT-1"
        topic = ThesisTopic(
            owner_teacher_id=teacher.id,
            title="Registrar topic",
            abstract="Registrar topic abstract.",
            modality="A",
            main_area_id=area_id,
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        session.add(topic)
        session.flush()
        thesis = Thesis(
            student_id=student.id,
            source_topic_id=topic.id,
            degree_id=degree_id,
            title=topic.title,
            abstract=topic.abstract,
            modality="A",
            main_area_id=area_id,
            credits=12,
            status=ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value,
        )
        session.add(thesis)
        session.flush()
        task = RegistrarTask(
            task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
            status=RegistrarTaskStatus.PENDING.value,
            thesis_id=thesis.id,
            student_registrar_user_id=student.registrar_user_id,
            student_name=student.person.display_name,
            degree_codes="REG-DEG",
            title=thesis.title,
            modality=thesis.modality,
            credits=thesis.credits,
            approver_name=teacher.person.display_name,
            academic_year_id=year_id,
            dedupe_key=f"thesis-inscription:{thesis.id}",
        )
        session.add(task)
        session.flush()
        task_id = task.id
        thesis_id = thesis.id

    clerk_email = "registrar.clerk@example.com"
    create_account(
        database,
        email=clerk_email,
        password="Clerk-Registrar-2026!Aa",
        roles=(Role.CLERK_PLAIN,),
    )
    clerk = TestClient(admin.app)
    with clerk:
        login(clerk, clerk_email, "Clerk-Registrar-2026!Aa")
        tasks = clerk.get("/api/v1/registrar/tasks", params={"status": "PENDING"})
        assert tasks.status_code == 200, tasks.text
        assert tasks.json()["total"] == 1
        task_version = tasks.json()["items"][0]["version"]
        invalid = clerk.post(
            f"/api/v1/registrar/tasks/{task_id}/complete",
            headers=csrf(clerk),
            json={
                "outcome": "REJECTED",
                "academic_year_id": year_id,
                "external_reference": "REG-REJECT-1",
                "notes": "The registrar rejected the inscription.",
                "version": task_version,
            },
        )
        assert invalid.status_code == 422, invalid.text
        rejected = clerk.post(
            f"/api/v1/registrar/tasks/{task_id}/complete",
            headers=csrf(clerk),
            json={
                "outcome": "REJECTED",
                "academic_year_id": year_id,
                "external_reference": "REG-REJECT-1",
                "rejection_reason": "THESIS_DATA_MISMATCH",
                "notes": "The registrar rejected the inscription.",
                "version": task_version,
            },
        )
        assert rejected.status_code == 200, rejected.text
        detail = rejected.json()
        assert detail["status"] == "FAILED"
        assert detail["thesis_status"] == "REGISTRAR_INSCRIPTION_REJECTED"
        assert detail["rejection_reason"] == "THESIS_DATA_MISMATCH"
        assert detail["events"][0]["status"] == "REJECTED"
        duplicate = clerk.post(
            f"/api/v1/registrar/tasks/{task_id}/complete",
            headers=csrf(clerk),
            json={
                "outcome": "REJECTED",
                "academic_year_id": year_id,
                "external_reference": "REG-REJECT-1",
                "rejection_reason": "THESIS_DATA_MISMATCH",
                "notes": "The registrar rejected the inscription.",
                "version": task_version,
            },
        )
        assert duplicate.status_code == 200, duplicate.text
        assert len(duplicate.json()["events"]) == 1
        mismatch = clerk.post(
            f"/api/v1/registrar/tasks/{task_id}/complete",
            headers=csrf(clerk),
            json={
                "outcome": "CONFIRMED",
                "academic_year_id": year_id,
                "external_reference": "REG-REJECT-1",
                "version": task_version,
            },
        )
        assert mismatch.status_code == 409, mismatch.text

    with database.read_session() as session:
        thesis = session.get(Thesis, thesis_id)
        assert thesis is not None
        assert thesis.status == ThesisStatus.REGISTRAR_INSCRIPTION_REJECTED.value
        old_task = session.get(RegistrarTask, task_id)
        assert old_task is not None
        assert old_task.status == RegistrarTaskStatus.FAILED.value

    reopened = admin.post(
        f"/api/v1/registrar/tasks/{task_id}/reopen",
        headers=headers,
    )
    assert reopened.status_code == 200, reopened.text
    reopened_task = reopened.json()
    assert reopened_task["id"] != task_id
    assert reopened_task["status"] == "PENDING"
    assert reopened_task["thesis_status"] == "PENDING_REGISTRAR_INSCRIPTION"

    with database.read_session() as session:
        assert session.get(RegistrarTask, task_id).status == RegistrarTaskStatus.FAILED.value
        assert session.get(RegistrarTask, reopened_task["id"]).status == "PENDING"

    with database.write_session() as session:
        thesis = session.get(Thesis, thesis_id)
        assert thesis is not None
        thesis.status = ThesisStatus.CANCELLED.value

    reconciliation = admin.post(
        f"/api/v1/registrar/tasks/{reopened_task['id']}/complete",
        headers=headers,
        json={
            "outcome": "CONFIRMED",
            "academic_year_id": year_id,
            "external_reference": "REG-LATE-1",
            "notes": "Late registrar confirmation after cancellation.",
            "version": reopened_task["version"],
        },
    )
    assert reconciliation.status_code == 200, reconciliation.text
    assert reconciliation.json()["status"] == "CANCELLED"
    assert reconciliation.json()["events"][0]["status"] == "RECONCILIATION"
    with database.read_session() as session:
        thesis = session.get(Thesis, thesis_id)
        assert thesis is not None
        assert thesis.status == ThesisStatus.CANCELLED.value

    teacher = TestClient(admin.app)
    with teacher:
        login(teacher, teacher_email, "Teacher-Registrar-2026!Aa")
        forbidden = teacher.get("/api/v1/registrar/tasks")
        assert forbidden.status_code == 403
