"""Policy tests for degree disablement and topic inactivity."""

from __future__ import annotations

from datetime import UTC, date, datetime

from fastapi.testclient import TestClient

from backend.modules.identity.roles import Role
from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import (
    AcademicYear,
    Degree,
    DoubleDegreeBase,
    KnowledgeArea,
    Term,
)
from backend.modules.registrar.models import RegistrarTask
from backend.modules.theses.models import Thesis, TopicRequest
from backend.modules.topics.inactivity import expire_inactive_topics
from backend.modules.topics.models import ThesisTopic, ThesisTopicDegree
from backend.platform.db import Database
from backend.shared.domain import (
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisStatus,
    ThesisTopicStatus,
    TopicRequestStatus,
)
from tests.support import complete_mfa, create_account


def test_topic_inactivity_setting_and_expiry(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    initial = admin.get("/api/v1/admin/settings")
    assert initial.status_code == 200, initial.text
    assert initial.json()["topic_inactivity"]["terms"] == 2
    assert initial.json()["topic_inactivity"]["version"] == 1

    updated = admin.put(
        "/api/v1/admin/settings/topic-inactivity",
        headers=headers,
        json={"terms": 3, "version": 1},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["terms"] == 3
    assert updated.json()["version"] == 1

    teacher_email = "inactive.teacher@example.com"
    student_email = "inactive.student@example.com"
    with database.write_session() as session:
        year = AcademicYear(
            code="INACTIVE-YEAR",
            name="Inactive year",
            starts_on=date(2024, 1, 1),
            ends_on=date(2026, 12, 31),
        )
        session.add(year)
        session.flush()
        session.add_all(
            [
                Term(
                    academic_year_id=year.id,
                    code="T1",
                    name="Term 1",
                    sequence=1,
                    starts_on=date(2024, 2, 1),
                    ends_on=date(2024, 6, 30),
                    inscription_deadline=datetime(2024, 1, 1, tzinfo=UTC),
                    enrolment_opens_at=datetime(2024, 1, 1, tzinfo=UTC),
                    enrolment_closes_at=datetime(2024, 1, 2, tzinfo=UTC),
                    status=RecordStatus.ACTIVE.value,
                ),
                Term(
                    academic_year_id=year.id,
                    code="T2",
                    name="Term 2",
                    sequence=2,
                    starts_on=date(2024, 9, 1),
                    ends_on=date(2025, 1, 31),
                    inscription_deadline=datetime(2024, 8, 1, tzinfo=UTC),
                    enrolment_opens_at=datetime(2024, 8, 1, tzinfo=UTC),
                    enrolment_closes_at=datetime(2024, 8, 2, tzinfo=UTC),
                    status=RecordStatus.ACTIVE.value,
                ),
            ]
        )
        area = KnowledgeArea(
            code="INACTIVE-AREA",
            name="Inactive area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add(area)
    create_account(
        database,
        email=teacher_email,
        password="Teacher-Inactive-2026!Aa",
        roles=(Role.TEACHER,),
    )
    create_account(
        database,
        email=student_email,
        password="Student-Inactive-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        area = session.query(KnowledgeArea).filter(KnowledgeArea.code == "INACTIVE-AREA").one()
        topic = ThesisTopic(
            owner_teacher_id=teacher.id,
            title="Inactive topic",
            abstract="Inactive topic abstract.",
            modality="A",
            main_area_id=area.id,
            status=ThesisTopicStatus.OPEN.value,
            last_interest_at=datetime(2024, 1, 1, tzinfo=UTC),
        )
        session.add(topic)
        session.flush()
        topic_id = topic.id
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        request = TopicRequest(
            topic_id=topic.id,
            student_id=student.id,
            degree_id=student.degree_id,
            status=TopicRequestStatus.PENDING.value,
        )
        session.add(request)
        session.flush()
        request_id = request.id

    now = datetime(2026, 11, 4, tzinfo=UTC)
    assert expire_inactive_topics(database, now=now) == 0
    with database.read_session() as session:
        assert session.get(ThesisTopic, topic_id).status == ThesisTopicStatus.OPEN.value

    updated = admin.put(
        "/api/v1/admin/settings/topic-inactivity",
        headers=headers,
        json={"terms": 2, "version": 1},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["version"] == 2
    assert expire_inactive_topics(database, now=now) == 0
    with database.write_session() as session:
        request = session.get(TopicRequest, request_id)
        assert request is not None
        request.status = TopicRequestStatus.CANCELLED.value
    assert expire_inactive_topics(database, now=now) == 1
    with database.read_session() as session:
        assert session.get(ThesisTopic, topic_id).status == ThesisTopicStatus.DRAFT.value

    clerk_email = "inactive.clerk.admin@example.com"
    create_account(
        database,
        email=clerk_email,
        password="Clerk-Admin-Inactive-2026!Aa",
        roles=(Role.CLERK_ADMIN,),
    )
    clerk = TestClient(admin.app)
    with clerk:
        login = clerk.post(
            "/api/v1/auth/login",
            json={
                "login_id": clerk_email.split("@", 1)[0],
                "password": "Clerk-Admin-Inactive-2026!Aa",
            },
        )
        assert login.status_code == 200, login.text
        if login.json().get("next_step") == "MFA_SETUP":
            complete_mfa(clerk)
        readable = clerk.get("/api/v1/admin/settings/topic-inactivity")
        assert readable.status_code == 200, readable.text
        denied = clerk.put(
            "/api/v1/admin/settings/topic-inactivity",
            headers={"X-CSRF-Token": clerk.cookies["tfemngr_csrf"]},
            json={"terms": 4, "version": readable.json()["version"]},
        )
        assert denied.status_code == 403, denied.text


def test_degree_disable_cancels_non_inscribed_work(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    teacher_email = "disable.teacher@example.com"
    student_email = "disable.student@example.com"
    with database.write_session() as session:
        base_one = Degree(
            code="DIS-B1",
            name="Base one",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        base_two = Degree(
            code="DIS-B2",
            name="Base two",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        double = Degree(
            code="DIS-D",
            name="Double degree",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.DOUBLE.value,
            tfe_credits=None,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(
            code="DIS-AREA",
            name="Disable area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([base_one, base_two, double, area])
        session.flush()
        session.add_all(
            [
                DoubleDegreeBase(
                    double_degree_id=double.id,
                    base_degree_id=base_one.id,
                    position=1,
                ),
                DoubleDegreeBase(
                    double_degree_id=double.id,
                    base_degree_id=base_two.id,
                    position=2,
                ),
            ]
        )

    create_account(
        database,
        email=teacher_email,
        password="Teacher-Disable-2026!Aa",
        roles=(Role.TEACHER,),
    )
    create_account(
        database,
        email=student_email,
        password="Student-Disable-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        double = session.query(Degree).filter(Degree.code == "DIS-D").one()
        area = session.query(KnowledgeArea).filter(KnowledgeArea.code == "DIS-AREA").one()
        student.degree_id = double.id
        student.registrar_user_id = "REG-DISABLE-1"

        open_topic = ThesisTopic(
            owner_teacher_id=teacher.id,
            title="Open disabled topic",
            abstract="Open disabled abstract.",
            modality="A",
            main_area_id=area.id,
            status=ThesisTopicStatus.OPEN.value,
        )
        draft_topic = ThesisTopic(
            owner_teacher_id=teacher.id,
            title="Draft disabled topic",
            abstract="Draft disabled abstract.",
            modality="A",
            main_area_id=area.id,
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        inscribed_topic = ThesisTopic(
            owner_teacher_id=teacher.id,
            title="Inscribed disabled topic",
            abstract="Inscribed disabled abstract.",
            modality="A",
            main_area_id=area.id,
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        session.add_all([open_topic, draft_topic, inscribed_topic])
        session.flush()
        for topic in (open_topic, draft_topic, inscribed_topic):
            session.add(ThesisTopicDegree(topic_id=topic.id, degree_id=double.id))
        session.flush()

        open_request = TopicRequest(
            topic_id=open_topic.id,
            student_id=student.id,
            degree_id=double.id,
            status=TopicRequestStatus.PENDING.value,
        )
        draft_request = TopicRequest(
            topic_id=draft_topic.id,
            student_id=student.id,
            degree_id=double.id,
            status=TopicRequestStatus.ACCEPTED.value,
        )
        inscribed_request = TopicRequest(
            topic_id=inscribed_topic.id,
            student_id=student.id,
            degree_id=double.id,
            status=TopicRequestStatus.ACCEPTED.value,
        )
        session.add_all([open_request, draft_request, inscribed_request])
        session.flush()
        draft_thesis = Thesis(
            student_id=student.id,
            source_topic_id=draft_topic.id,
            degree_id=double.id,
            title=draft_topic.title,
            abstract=draft_topic.abstract,
            modality="A",
            main_area_id=area.id,
            credits=24,
            status=ThesisStatus.DRAFT.value,
        )
        inscribed_thesis = Thesis(
            student_id=student.id,
            source_topic_id=inscribed_topic.id,
            degree_id=double.id,
            title=inscribed_topic.title,
            abstract=inscribed_topic.abstract,
            modality="A",
            main_area_id=area.id,
            credits=24,
            status=ThesisStatus.INSCRIBED.value,
        )
        session.add_all([draft_thesis, inscribed_thesis])
        session.flush()
        session.add(
            RegistrarTask(
                task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
                status=RegistrarTaskStatus.PENDING.value,
                thesis_id=draft_thesis.id,
                student_registrar_user_id=student.registrar_user_id,
                student_name=student.person.display_name,
                degree_codes="DIS-D",
                title=draft_thesis.title,
                modality="A",
                credits=24,
                approver_name=teacher.person.display_name,
                dedupe_key=f"thesis-inscription:{draft_thesis.id}",
            )
        )
        session.flush()
        open_topic_id = open_topic.id
        draft_topic_id = draft_topic.id
        inscribed_topic_id = inscribed_topic.id
        open_request_id = open_request.id
        draft_request_id = draft_request.id
        inscribed_request_id = inscribed_request.id
        draft_thesis_id = draft_thesis.id
        inscribed_thesis_id = inscribed_thesis.id
        base_one_id = session.query(Degree).filter(Degree.code == "DIS-B1").one().id
        base_one_version = session.query(Degree).filter(Degree.code == "DIS-B1").one().version
        double_id = double.id

    disabled = admin.patch(
        f"/api/v1/degrees/{base_one_id}",
        headers=headers,
        json={"status": "DISABLED", "version": base_one_version},
    )
    assert disabled.status_code == 200, disabled.text

    with database.read_session() as session:
        assert session.get(Degree, double_id).status == RecordStatus.DISABLED.value
        assert session.get(ThesisTopic, open_topic_id).status == ThesisTopicStatus.DRAFT.value
        assert session.get(ThesisTopic, draft_topic_id).status == ThesisTopicStatus.DRAFT.value
        assert (
            session.get(ThesisTopic, inscribed_topic_id).status == ThesisTopicStatus.ASSIGNED.value
        )
        assert (
            session.get(TopicRequest, open_request_id).status == TopicRequestStatus.CANCELLED.value
        )
        assert (
            session.get(TopicRequest, draft_request_id).status == TopicRequestStatus.CANCELLED.value
        )
        assert (
            session.get(TopicRequest, inscribed_request_id).status
            == TopicRequestStatus.ACCEPTED.value
        )
        assert session.get(Thesis, draft_thesis_id).status == ThesisStatus.CANCELLED.value
        assert session.get(Thesis, inscribed_thesis_id).status == ThesisStatus.INSCRIBED.value
        assert (
            session.query(RegistrarTask)
            .filter(RegistrarTask.thesis_id == draft_thesis_id)
            .one()
            .status
            == RegistrarTaskStatus.CANCELLED.value
        )
