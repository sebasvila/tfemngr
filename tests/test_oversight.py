"""Tests for the oversight views and contact-email privacy."""

from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.identity.roles import Role
from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import Degree, KnowledgeArea
from backend.modules.theses.models import (
    Thesis,
    ThesisDegree,
    ThesisSupervisor,
    TopicRequest,
)
from backend.modules.topics.models import (
    ConfidentialityRequest,
    ThesisTopic,
    ThesisTopicCoadvisor,
    ThesisTopicDegree,
)
from backend.platform.db import Database
from backend.shared.domain import (
    ConfidentialityReason,
    ConfidentialityStatus,
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    ThesisDegreeKind,
    ThesisModality,
    ThesisStatus,
    ThesisSupervisorRole,
    ThesisTopicStatus,
    TopicRequestStatus,
)
from backend.shared.time import utc_now
from tests.support import create_account


def login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text


def test_teacher_overview_and_contact_emails(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, _, _ = superuser_client
    owner_email = "oversight.owner@example.com"
    other_teacher_email = "oversight.other@example.com"
    vice_email = "oversight.vice@example.com"
    clerk_email = "oversight.clerk@example.com"
    student_email = "oversight.student@example.com"
    create_account(
        database,
        email=owner_email,
        password="Owner-Overview-2026!Aa",
        roles=(Role.TEACHER,),
    )
    create_account(
        database,
        email=other_teacher_email,
        password="Other-Overview-2026!Aa",
        roles=(Role.TEACHER,),
    )
    create_account(
        database,
        email=vice_email,
        password="Vice-Overview-2026!Aa",
        roles=(Role.VICEDEAN,),
    )
    create_account(
        database,
        email=clerk_email,
        password="Clerk-Overview-2026!Aa",
        roles=(Role.CLERK_PLAIN,),
    )
    create_account(
        database,
        email=student_email,
        password="Student-Overview-2026!Aa",
        roles=(Role.STUDENT,),
    )

    with database.write_session() as session:
        degree = Degree(
            code="OV-DEG",
            name="Overview degree",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(
            code="OV-AREA",
            name="Overview area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([degree, area])
        session.flush()

        owner = session.scalar(select(Teacher).where(Teacher.person.has(email=owner_email)))
        other_teacher = session.scalar(
            select(Teacher).where(Teacher.person.has(email=other_teacher_email))
        )
        vice = session.scalar(select(Teacher).where(Teacher.person.has(email=vice_email)))
        student = session.scalar(select(Student).where(Student.person.has(email=student_email)))
        assert owner is not None and other_teacher is not None and vice is not None
        assert student is not None
        student.degree_id = degree.id
        student.registrar_user_id = "OV-REG-1"

        published = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Published overview topic",
            abstract="Published abstract",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.OPEN.value,
        )
        assigned = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Assigned overview topic",
            abstract="Assigned abstract",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        confidential = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Confidential overview topic",
            abstract="Confidential abstract",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.OPEN.value,
        )
        draft = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Draft overview topic",
            abstract="Draft abstract",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.DRAFT.value,
        )
        pending = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Pending overview topic",
            abstract="Pending abstract",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.CONFIDENTIALITY_APPROVAL.value,
        )
        vice_owned = ThesisTopic(
            owner_teacher_id=vice.id,
            title="Vice owned topic",
            abstract="Vice owned abstract",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.OPEN.value,
        )
        vice_coadvised = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Vice co-advised topic",
            abstract="Vice co-advised abstract",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.OPEN.value,
        )
        session.add_all(
            [published, assigned, confidential, draft, pending, vice_owned, vice_coadvised]
        )
        session.flush()

        for topic in (
            published,
            assigned,
            confidential,
            draft,
            pending,
            vice_owned,
            vice_coadvised,
        ):
            session.add(ThesisTopicDegree(topic_id=topic.id, degree_id=degree.id))
        session.add(ThesisTopicCoadvisor(topic_id=published.id, teacher_id=other_teacher.id))
        session.add(ThesisTopicCoadvisor(topic_id=vice_coadvised.id, teacher_id=vice.id))
        session.add(
            ConfidentialityRequest(
                topic_id=confidential.id,
                reason=ConfidentialityReason.CONFIDENTIAL_INDUSTRY_CONTRACT.value,
                justification="A private contract requires restricted access.",
                status=ConfidentialityStatus.APPROVED.value,
                window_months=6,
                decided_at=utc_now() - timedelta(days=30),
            )
        )
        session.add(
            ConfidentialityRequest(
                topic_id=pending.id,
                reason=ConfidentialityReason.INVENTION_OR_PATENT.value,
                justification="A patent is being prepared.",
                status=ConfidentialityStatus.PENDING.value,
                window_months=6,
            )
        )
        accepted = TopicRequest(
            topic_id=assigned.id,
            student_id=student.id,
            degree_id=degree.id,
            status=TopicRequestStatus.ACCEPTED.value,
        )
        session.add(accepted)
        session.flush()
        thesis = Thesis(
            student_id=student.id,
            source_topic_id=assigned.id,
            degree_id=degree.id,
            title=assigned.title,
            abstract=assigned.abstract,
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            credits=12,
            status=ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value,
        )
        session.add(thesis)
        session.flush()
        session.add(
            ThesisDegree(
                thesis_id=thesis.id,
                degree_id=degree.id,
                kind=ThesisDegreeKind.PRIMARY.value,
                code=degree.code,
                name=degree.name,
                level=degree.level,
                tfe_credits=12,
            )
        )
        session.add(
            ThesisSupervisor(
                thesis_id=thesis.id,
                role=ThesisSupervisorRole.ADVISOR.value,
                teacher_id=owner.id,
            )
        )
        thesis_id = thesis.id

    teacher_client = TestClient(admin.app)
    with teacher_client:
        login(teacher_client, other_teacher_email, "Other-Overview-2026!Aa")
        topics = teacher_client.get("/api/v1/tfe-overview/topics")
        assert topics.status_code == 403
        theses = teacher_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL"},
        )
        assert theses.status_code == 403
        own_progress = teacher_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "MINE"},
        )
        assert own_progress.status_code == 200, own_progress.text
        assert own_progress.json()["items"] == []

    vice_client = TestClient(admin.app)
    with vice_client:
        login(vice_client, vice_email, "Vice-Overview-2026!Aa")
        own_topics = vice_client.get("/api/v1/topics")
        assert own_topics.status_code == 200, own_topics.text
        own_titles = {item["title"] for item in own_topics.json()["items"]}
        assert {"Vice owned topic", "Vice co-advised topic"} <= own_titles
        assert own_topics.json()["status_counts"]["OPEN"] >= 2
        assert "Published overview topic" not in own_titles
        own_requests = vice_client.get(
            "/api/v1/topic-requests",
            params={"workspace": "TEACHER"},
        )
        assert own_requests.status_code == 200, own_requests.text
        assert own_requests.json()["total"] == 0
        topics = vice_client.get("/api/v1/tfe-overview/topics")
        assert topics.status_code == 200, topics.text
        assert topics.json()["degrees"] == ["OV-DEG"]
        assert topics.json()["total"] == 4
        items = topics.json()["items"]
        titles = {item["title"] for item in items}
        assert "Published overview topic" in titles
        assert "Confidential overview topic" in titles
        assert "Vice owned topic" in titles
        assert "Vice co-advised topic" in titles
        assert "Assigned overview topic" not in titles
        assert "Draft overview topic" not in titles
        assert "Pending overview topic" not in titles
        confidential_item = next(item for item in items if item["title"] == confidential.title)
        assert confidential_item["abstract"] == "Confidential abstract"
        assert confidential_item["owner_short_name"] == "O. User"
        assert confidential_item["main_area"]["name"] == "Overview area"
        assert confidential_item["confidentiality_status"] == "APPROVED"
        assert confidential_item["embargo_months"] == 6
        assert "main_area_name" not in confidential_item
        assert "owner_email" not in confidential_item
        theses = vice_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL"},
        )
        assert theses.status_code == 200, theses.text
        thesis_items = theses.json()["items"]
        assert len(thesis_items) == 1
        assert thesis_items[0]["id"] == thesis_id
        assert thesis_items[0]["owner_name"] == "oversight.owner User"
        assert thesis_items[0]["owner_short_name"] == "O. User"
        assert thesis_items[0]["student_name"] == "oversight.student User"
        assert thesis_items[0]["student_short_name"] == "O. User"
        assert thesis_items[0]["degree_codes"] == ["OV-DEG"]
        assert thesis_items[0]["primary_degree_code"] == "OV-DEG"
        assert thesis_items[0]["supervisors"][0]["role"] == "ADVISOR"
        assert thesis_items[0]["your_role"] is None
        assert theses.json()["degrees"] == ["OV-DEG"]
        assert theses.json()["calls"] == []
        assert theses.json()["has_no_call"] is True

        by_degree = vice_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL", "degree_code": "OV-DEG"},
        )
        assert by_degree.status_code == 200, by_degree.text
        assert by_degree.json()["total"] == 1
        by_other_degree = vice_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL", "degree_code": "OTHER"},
        )
        assert by_other_degree.status_code == 200, by_other_degree.text
        assert by_other_degree.json()["total"] == 0
        by_state = vice_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL", "visible_state": "AWAITING_INSCRIPTION"},
        )
        assert by_state.status_code == 200, by_state.text
        assert by_state.json()["total"] == 1
        by_search = vice_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL", "search": "Assigned overview"},
        )
        assert by_search.status_code == 200, by_search.text
        assert by_search.json()["total"] == 1
        no_call = vice_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL", "no_call": "true"},
        )
        assert no_call.status_code == 200, no_call.text
        assert no_call.json()["total"] == 1
        not_confidential = vice_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL", "confidentiality": "NOT_CONFIDENTIAL"},
        )
        assert not_confidential.status_code == 200, not_confidential.text
        assert not_confidential.json()["total"] == 1

        open_topics = vice_client.get(
            "/api/v1/tfe-overview/topics",
            params={"degree_code": "OV-DEG", "confidentiality": "NOT_CONFIDENTIAL"},
        )
        assert open_topics.status_code == 200, open_topics.text
        assert open_topics.json()["total"] == 3
        approved_topics = vice_client.get(
            "/api/v1/tfe-overview/topics",
            params={"confidentiality": "APPROVED"},
        )
        assert approved_topics.status_code == 200, approved_topics.text
        assert [item["title"] for item in approved_topics.json()["items"]] == [
            "Confidential overview topic"
        ]
        searched_topics = vice_client.get(
            "/api/v1/tfe-overview/topics",
            params={"search": "Vice"},
        )
        assert searched_topics.status_code == 200, searched_topics.text
        assert searched_topics.json()["total"] == 2

    clerk_client = TestClient(admin.app)
    with clerk_client:
        login(clerk_client, clerk_email, "Clerk-Overview-2026!Aa")
        staff_topics = clerk_client.get("/api/v1/tfe-overview/topics")
        assert staff_topics.status_code == 200, staff_topics.text
        staff_theses = clerk_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL"},
        )
        assert staff_theses.status_code == 200, staff_theses.text
        assert len(staff_theses.json()["items"]) == 1

    student_client = TestClient(admin.app)
    with student_client:
        login(student_client, student_email, "Student-Overview-2026!Aa")
        denied = student_client.get("/api/v1/tfe-overview/topics")
        assert denied.status_code == 403
        catalogue = student_client.get("/api/v1/topics")
        assert catalogue.status_code == 200, catalogue.text
        published_item = next(
            item for item in catalogue.json()["items"] if item["id"] == published.id
        )
        assert published_item["owner_email"] == owner_email
        assert published_item["coadvisor"]["email"] == other_teacher_email
        requested_detail = student_client.get(f"/api/v1/topics/{assigned.id}")
        assert requested_detail.status_code == 200, requested_detail.text
        assert requested_detail.json()["abstract"] == "Assigned abstract"

    owner_client = TestClient(admin.app)
    with owner_client:
        login(owner_client, owner_email, "Owner-Overview-2026!Aa")
        requests = owner_client.get("/api/v1/topic-requests")
        assert requests.status_code == 200, requests.text
        accepted_item = next(
            item for item in requests.json()["items"] if item["topic_id"] == assigned.id
        )
        assert accepted_item["student_email"] == student_email
        assigned_requests = owner_client.get(
            "/api/v1/topic-requests",
            params={"topic_status": "ASSIGNED"},
        )
        assert assigned_requests.status_code == 200, assigned_requests.text
        assert assigned_requests.json()["total"] == 1
        open_requests = owner_client.get(
            "/api/v1/topic-requests",
            params={"topic_status": "OPEN"},
        )
        assert open_requests.status_code == 200, open_requests.text
        assert open_requests.json()["total"] == 0
        thesis_detail = owner_client.get(f"/api/v1/theses/{thesis_id}")
        assert thesis_detail.status_code == 200, thesis_detail.text
        assert thesis_detail.json()["student_email"] == student_email
        assert thesis_detail.json()["main_area"]["name"] == "Overview area"
        own_progress = owner_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "MINE"},
        )
        assert own_progress.status_code == 200, own_progress.text
        own_items = own_progress.json()["items"]
        assert [item["id"] for item in own_items] == [thesis_id]
        assert own_items[0]["student_email"] == student_email
        assert own_items[0]["modality"]
        all_progress = owner_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL"},
        )
        assert all_progress.status_code == 403
        other_progress = TestClient(admin.app)
        with other_progress:
            login(other_progress, other_teacher_email, "Other-Overview-2026!Aa")
            unrelated = other_progress.get(
                "/api/v1/tfe-overview/theses",
                params={"scope": "MINE"},
            )
        assert unrelated.status_code == 200, unrelated.text
        assert unrelated.json()["items"] == []
