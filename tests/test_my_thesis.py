"""Tests for the student's own-thesis endpoint."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.modules.identity.roles import Role
from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import Degree, KnowledgeArea
from backend.modules.theses.models import Thesis, TopicRequest
from backend.modules.topics.models import ThesisTopic, ThesisTopicDegree
from backend.platform.db import Database
from backend.shared.domain import (
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    ThesisModality,
    ThesisStatus,
    ThesisTopicStatus,
    TopicRequestStatus,
)
from tests.support import create_account


def login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text


def _seed_draft_thesis(database: Database) -> str:
    owner_email = "mythesis.owner@example.com"
    student_email = "mythesis.student@example.com"
    create_account(
        database,
        email=owner_email,
        password="Owner-MyThesis-2026!Aa",
        roles=(Role.TEACHER,),
    )
    create_account(
        database,
        email=student_email,
        password="Student-MyThesis-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        degree = Degree(
            code="MT-DEG",
            name="My thesis degree",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(
            code="MT-AREA",
            name="My thesis area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([degree, area])
        session.flush()

        owner = session.query(Teacher).filter(Teacher.person.has(email=owner_email)).one()
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        student.degree_id = degree.id
        student.registrar_user_id = "MT-REG-1"

        topic = ThesisTopic(
            owner_teacher_id=owner.id,
            title="My thesis topic",
            abstract="My thesis abstract.",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        session.add(topic)
        session.flush()
        session.add(ThesisTopicDegree(topic_id=topic.id, degree_id=degree.id))
        thesis = Thesis(
            student_id=student.id,
            source_topic_id=topic.id,
            degree_id=degree.id,
            title=topic.title,
            abstract=topic.abstract,
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            credits=12,
            status=ThesisStatus.DRAFT.value,
        )
        session.add(thesis)
        session.flush()
        session.add(
            TopicRequest(
                topic_id=topic.id,
                student_id=student.id,
                degree_id=degree.id,
                status=TopicRequestStatus.ACCEPTED.value,
            )
        )
        return thesis.id


def test_my_thesis_returns_the_students_current_thesis(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, _, _ = superuser_client
    thesis_id = _seed_draft_thesis(database)

    student = TestClient(admin.app)
    with student:
        login(student, "mythesis.student@example.com", "Student-MyThesis-2026!Aa")
        response = student.get("/api/v1/my-thesis")
        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["id"] == thesis_id
        assert payload["status"] == "DRAFT"
        assert payload["student_email"] == "mythesis.student@example.com"

    teacher = TestClient(admin.app)
    with teacher:
        login(teacher, "mythesis.owner@example.com", "Owner-MyThesis-2026!Aa")
        forbidden = teacher.get("/api/v1/my-thesis")
        assert forbidden.status_code == 403


def test_my_thesis_is_empty_without_a_current_thesis(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, _, _ = superuser_client
    create_account(
        database,
        email="mythesis.empty@example.com",
        password="Student-MyThesis-Empty-2026!Aa",
        roles=(Role.STUDENT,),
    )

    student = TestClient(admin.app)
    with student:
        login(student, "mythesis.empty@example.com", "Student-MyThesis-Empty-2026!Aa")
        response = student.get("/api/v1/my-thesis")
        assert response.status_code == 200, response.text
        assert response.json() is None
