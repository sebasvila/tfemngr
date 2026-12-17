"""Regression tests that keep list endpoints free of per-row query fan-out."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.identity.roles import Role
from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import Degree, KnowledgeArea
from backend.modules.theses.models import (
    Thesis,
    ThesisAgreement,
    ThesisDegree,
    ThesisSupervisor,
)
from backend.modules.topics.models import ThesisTopic, ThesisTopicDegree
from backend.platform.db import Database
from backend.shared.domain import (
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    ThesisDegreeKind,
    ThesisModality,
    ThesisStatus,
    ThesisSupervisorRole,
    ThesisTopicStatus,
)
from tests.support import count_selects, create_account

PASSWORD = "Query-Count-2026!Aa"


def login(client: TestClient, email: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": PASSWORD},
    )
    assert response.status_code == 200, response.text


def _teacher_topic(
    session: Session,
    *,
    teacher: Teacher,
    degree: Degree,
    area: KnowledgeArea,
    index: int,
) -> ThesisTopic:
    topic = ThesisTopic(
        owner_teacher_id=teacher.id,
        title=f"Topic {index}",
        abstract=f"Topic abstract {index}",
        modality=ThesisModality.A.value,
        main_area_id=area.id,
        status=ThesisTopicStatus.OPEN.value,
    )
    session.add(topic)
    session.flush()
    session.add(
        ThesisTopicDegree(
            topic_id=topic.id,
            degree_id=degree.id,
        )
    )
    return topic


def test_topic_list_query_count_does_not_grow_with_rows(
    app: FastAPI,
    database: Database,
) -> None:
    teacher_email = "query.topic.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.scalar(select(Teacher).where(Teacher.person.has(email=teacher_email)))
        assert teacher is not None
        degree = Degree(
            code="Q-TOPIC-DEG",
            name="Query topic degree",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(
            code="Q-TOPIC-AREA",
            name="Query topic area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([degree, area])
        session.flush()
        _teacher_topic(
            session,
            teacher=teacher,
            degree=degree,
            area=area,
            index=1,
        )

    with TestClient(app) as client:
        login(client, teacher_email)
        with count_selects(app.state.database) as one_row:
            response = client.get("/api/v1/topics", params={"limit": 100})
            assert response.status_code == 200, response.text

        with database.write_session() as session:
            teacher = session.scalar(select(Teacher).where(Teacher.person.has(email=teacher_email)))
            degree = session.scalar(select(Degree).where(Degree.code == "Q-TOPIC-DEG"))
            area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == "Q-TOPIC-AREA"))
            assert teacher is not None and degree is not None and area is not None
            for index in range(2, 26):
                _teacher_topic(
                    session,
                    teacher=teacher,
                    degree=degree,
                    area=area,
                    index=index,
                )

        with count_selects(app.state.database) as many_rows:
            response = client.get("/api/v1/topics", params={"limit": 100})
            assert response.status_code == 200, response.text
            assert len(response.json()["items"]) == 25

    assert len(many_rows) <= len(one_row) + 2


def test_thesis_overview_query_count_does_not_grow_with_rows(
    app: FastAPI,
    database: Database,
) -> None:
    vice_email = "query.thesis.vice@example.com"
    student_email = "query.thesis.student@example.com"
    create_account(
        database,
        email=vice_email,
        password=PASSWORD,
        roles=(Role.VICEDEAN,),
    )
    create_account(
        database,
        email=student_email,
        password=PASSWORD,
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        vice = session.scalar(select(Teacher).where(Teacher.person.has(email=vice_email)))
        student = session.scalar(select(Student).where(Student.person.has(email=student_email)))
        assert vice is not None and student is not None
        degree = Degree(
            code="Q-THESIS-DEG",
            name="Query thesis degree",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(
            code="Q-THESIS-AREA",
            name="Query thesis area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([degree, area])
        session.flush()
        student.degree_id = degree.id
        topic = ThesisTopic(
            owner_teacher_id=vice.id,
            title="Query thesis topic",
            abstract="Query thesis abstract.",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        session.add(topic)
        session.flush()
        _thesis(
            session,
            student=student,
            teacher=vice,
            topic=topic,
            degree=degree,
            index=1,
        )

    with TestClient(app) as client:
        login(client, vice_email)
        with count_selects(app.state.database) as one_row:
            response = client.get(
                "/api/v1/tfe-overview/theses",
                params={"scope": "ALL", "limit": 100},
            )
            assert response.status_code == 200, response.text

        with database.write_session() as session:
            vice = session.scalar(select(Teacher).where(Teacher.person.has(email=vice_email)))
            student = session.scalar(select(Student).where(Student.person.has(email=student_email)))
            topic = session.scalar(
                select(ThesisTopic).where(ThesisTopic.title == "Query thesis topic")
            )
            degree = session.scalar(select(Degree).where(Degree.code == "Q-THESIS-DEG"))
            assert (
                vice is not None
                and student is not None
                and topic is not None
                and degree is not None
            )
            for index in range(2, 26):
                _thesis(
                    session,
                    student=student,
                    teacher=vice,
                    topic=topic,
                    degree=degree,
                    index=index,
                )

        with count_selects(app.state.database) as many_rows:
            response = client.get(
                "/api/v1/tfe-overview/theses",
                params={"scope": "ALL", "limit": 100},
            )
            assert response.status_code == 200, response.text
            assert len(response.json()["items"]) == 25

    assert len(many_rows) <= len(one_row) + 2


def _thesis(
    session: Session,
    *,
    student: Student,
    teacher: Teacher,
    topic: ThesisTopic,
    degree: Degree,
    index: int,
) -> Thesis:
    thesis = Thesis(
        student_id=student.id,
        source_topic_id=topic.id,
        degree_id=degree.id,
        title=f"Thesis {index}",
        abstract=f"Thesis abstract {index}",
        modality=ThesisModality.A.value,
        main_area_id=topic.main_area_id,
        credits=12,
        status=ThesisStatus.DRAFT.value,
    )
    session.add(thesis)
    session.flush()
    session.add_all(
        [
            ThesisDegree(
                thesis_id=thesis.id,
                degree_id=degree.id,
                kind=ThesisDegreeKind.PRIMARY.value,
                code=degree.code,
                name=degree.name,
                level=degree.level,
                tfe_credits=12,
            ),
            ThesisSupervisor(
                thesis_id=thesis.id,
                role=ThesisSupervisorRole.ADVISOR.value,
                teacher_id=teacher.id,
            ),
            ThesisAgreement(thesis_id=thesis.id),
        ]
    )
    return thesis


def test_query_count_header_is_opt_in(client) -> None:
    response = client.get("/health/ready", headers={"X-TFEM-Query-Count": "1"})
    assert response.status_code == 200, response.text
    assert int(response.headers["X-TFEM-Query-Count"]) >= 0
    plain = client.get("/health/ready")
    assert plain.status_code == 200, plain.text
    assert "X-TFEM-Query-Count" not in plain.headers
