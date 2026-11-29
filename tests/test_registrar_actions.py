"""Singular registrar actions, candidate downloads, and bulk inscription."""

from __future__ import annotations

import csv
import io

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.identity.roles import Role
from backend.modules.people.models import Student, Teacher
from backend.modules.registrar.models import CsvImportBatch, RegistrarEvent, RegistrarTask
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTopicStatus,
)
from tests.api import csrf_headers, login
from tests.support import create_account


def _setup_pending_inscription(
    admin: TestClient,
    headers: dict[str, str],
    database: Database,
) -> tuple[str, str, str, str]:
    degree = admin.post(
        "/api/v1/degrees",
        headers=headers,
        json={
            "code": "ACT-DEG",
            "name": "Actions degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    assert degree.status_code == 201, degree.text
    area = admin.post(
        "/api/v1/knowledge-areas",
        headers=headers,
        json={"code": "ACT-AREA", "name": "Actions area"},
    )
    assert area.status_code == 201, area.text
    year = admin.post(
        "/api/v1/academic-years",
        headers=headers,
        json={
            "code": "ACT-YEAR",
            "name": "Actions year",
            "starts_on": "2026-09-01",
            "ends_on": "2027-08-31",
        },
    )
    assert year.status_code == 201, year.text
    create_account(
        database,
        email="act.student@example.com",
        password="Act-Student-2026!Aa",
        roles=(Role.STUDENT,),
    )
    create_account(
        database,
        email="act.teacher@example.com",
        password="Act-Teacher-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        student = (
            session.query(Student).filter(Student.person.has(email="act.student@example.com")).one()
        )
        teacher = (
            session.query(Teacher).filter(Teacher.person.has(email="act.teacher@example.com")).one()
        )
        student.degree_id = degree.json()["id"]
        student.registrar_user_id = "ACT-REG-1"
        topic = ThesisTopic(
            owner_teacher_id=teacher.id,
            title="Actions thesis",
            abstract="Actions thesis abstract.",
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
            status=ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value,
        )
        session.add(thesis)
        session.flush()
        session.add(
            ThesisDegree(
                thesis_id=thesis.id,
                degree_id=degree.json()["id"],
                kind=ThesisDegreeKind.PRIMARY.value,
                code="ACT-DEG",
                name="Actions degree",
                level="UNDERGRADUATE",
                tfe_credits=12,
            )
        )
        task = RegistrarTask(
            task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
            status=RegistrarTaskStatus.PENDING.value,
            thesis_id=thesis.id,
            student_registrar_user_id=student.registrar_user_id,
            student_name=student.person.display_name,
            degree_codes="ACT-DEG",
            title=thesis.title,
            modality=thesis.modality,
            credits=thesis.credits,
            approver_name=teacher.person.display_name,
            academic_year_id=year.json()["id"],
            dedupe_key=f"thesis-inscription:{thesis.id}",
        )
        session.add(task)
        session.flush()
        return year.json()["id"], year.json()["code"], thesis.id, task.id


def _csv_row(*values: str) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "template_version",
            "task_id",
            "task_version",
            "outcome",
            "academic_year_code",
            "external_reference",
            "rejection_reason",
            "notes",
            "student_registrar_user_id",
            "thesis_id",
        ]
    )
    writer.writerow(values)
    return buffer.getvalue().encode("utf-8")


def test_context_exposes_one_action_resource_and_pending_task(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    _year_id, _year_code, thesis_id, task_id = _setup_pending_inscription(admin, headers, database)

    actions = admin.get(f"/api/v1/registrar/theses/{thesis_id}/actions")
    assert actions.status_code == 200, actions.text
    body = actions.json()
    assert body["inscription_task"]["id"] == task_id
    assert body["can_complete_inscription"] is True
    assert body["can_record_eligibility"] is True
    assert body["can_confirm_enrolment"] is True
    assert body["terms"] == []

    create_account(
        database,
        email="act.clerk@example.com",
        password="Act-Clerk-2026!Aa",
        roles=(Role.CLERK_PLAIN,),
    )
    clerk = TestClient(admin.app)
    with clerk:
        login(clerk, "act.clerk@example.com", "Act-Clerk-2026!Aa")
        clerk_actions = clerk.get(
            f"/api/v1/registrar/theses/{thesis_id}/actions",
            headers=csrf_headers(clerk),
        )
        assert clerk_actions.status_code == 200, clerk_actions.text
        assert clerk_actions.json()["can_record_eligibility"] is True
        assert clerk_actions.json()["can_cancel_enrolment"] is False


def test_bulk_inscription_export_and_apply(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    _year_id, year_code, thesis_id, task_id = _setup_pending_inscription(admin, headers, database)

    export = admin.get("/api/v1/registrar/inscription-candidates.csv")
    assert export.status_code == 200, export.text
    rows = list(csv.DictReader(io.StringIO(export.text)))
    assert len(rows) == 1
    assert rows[0]["task_id"] == task_id
    assert rows[0]["thesis_id"] == thesis_id
    task_version = int(rows[0]["task_version"])

    uploaded = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={
            "file": (
                "inscription.csv",
                _csv_row(
                    "inscription-v1",
                    task_id,
                    str(task_version),
                    "CONFIRMED",
                    year_code,
                    "ACT-INSC-1",
                    "",
                    "",
                    "ACT-REG-1",
                    thesis_id,
                ),
                "text/csv",
            )
        },
    )
    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json()["task_id"] is None
    assert uploaded.json()["rows"][0]["task_id"] == task_id
    assert uploaded.json()["rows"][0]["status"] == "VALID"

    applied = admin.post(
        f"/api/v1/registrar/imports/{uploaded.json()['id']}/apply",
        headers=headers,
    )
    assert applied.status_code == 200, applied.text
    assert applied.json()["applied_count"] == 1
    assert applied.json()["task_id"] is None
    with database.read_session() as session:
        task = session.get(RegistrarTask, task_id)
        assert task is not None
        assert task.status == RegistrarTaskStatus.COMPLETED.value
        thesis = session.get(Thesis, thesis_id)
        assert thesis is not None
        assert thesis.status == ThesisStatus.INSCRIBED.value
        registrar_event = session.scalar(
            select(RegistrarEvent).where(
                RegistrarEvent.task_id == task_id,
                RegistrarEvent.event_type == RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
            )
        )
        assert registrar_event is not None
        batch = session.get(CsvImportBatch, applied.json()["id"])
        assert batch is not None
        assert batch.task_id is None
