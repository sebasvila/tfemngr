"""Overview access rules for degree coordinators, including double degrees."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.identity.roles import Role
from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import Degree, DoubleDegreeBase, KnowledgeArea
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.modules.topics.models import ThesisTopic, ThesisTopicDegree
from backend.platform.db import Database
from backend.shared.domain import (
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    ThesisDegreeKind,
    ThesisModality,
    ThesisStatus,
    ThesisTopicStatus,
)
from tests.support import create_account, set_role_scopes


def login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text


def test_coordinator_overview_uses_exact_degree_scopes(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    app = superuser_client[0].app
    owner_email = "scope.owner@example.com"
    base_coordinator_email = "scope.base@example.com"
    double_coordinator_email = "scope.double@example.com"
    combined_coordinator_email = "scope.both@example.com"
    student_email = "scope.student@example.com"

    with database.write_session() as session:
        area = KnowledgeArea(
            code="SC-AREA",
            name="Scope area",
            status=RecordStatus.ACTIVE.value,
        )
        base_a = Degree(
            code="SC-A",
            name="Scope base A",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        base_b = Degree(
            code="SC-B",
            name="Scope base B",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        double = Degree(
            code="SC-DDST",
            name="Scope double degree",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.DOUBLE.value,
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([area, base_a, base_b, double])
        session.flush()
        session.add_all(
            [
                DoubleDegreeBase(
                    double_degree_id=double.id,
                    base_degree_id=base_a.id,
                    position=1,
                ),
                DoubleDegreeBase(
                    double_degree_id=double.id,
                    base_degree_id=base_b.id,
                    position=2,
                ),
            ]
        )
        session.flush()
        degree_a_id = base_a.id
        degree_b_id = base_b.id
        double_id = double.id
        area_id = area.id

    create_account(
        database,
        email=owner_email,
        password="Scope-Owner-2026!Aa",
        roles=(Role.TEACHER,),
    )
    create_account(
        database,
        email=base_coordinator_email,
        password="Scope-Base-2026!Aa",
        roles=(Role.TEACHER, Role.DEGREE_COORDINATOR),
    )
    create_account(
        database,
        email=double_coordinator_email,
        password="Scope-Double-2026!Aa",
        roles=(Role.TEACHER, Role.DEGREE_COORDINATOR),
    )
    create_account(
        database,
        email=combined_coordinator_email,
        password="Scope-Both-2026!Aa",
        roles=(Role.TEACHER, Role.DEGREE_COORDINATOR),
    )
    create_account(
        database,
        email=student_email,
        password="Scope-Student-2026!Aa",
        roles=(Role.STUDENT,),
    )

    with database.write_session() as session:
        owner = session.scalar(select(Teacher).where(Teacher.person.has(email=owner_email)))
        base_coordinator = session.scalar(
            select(Teacher).where(Teacher.person.has(email=base_coordinator_email))
        )
        double_coordinator = session.scalar(
            select(Teacher).where(Teacher.person.has(email=double_coordinator_email))
        )
        combined_coordinator = session.scalar(
            select(Teacher).where(Teacher.person.has(email=combined_coordinator_email))
        )
        student = session.scalar(select(Student).where(Student.person.has(email=student_email)))
        assert owner is not None
        assert base_coordinator is not None
        assert double_coordinator is not None
        assert combined_coordinator is not None
        assert student is not None
        student.degree_id = degree_a_id

        open_a = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Base A open topic",
            abstract="Base A abstract",
            modality=ThesisModality.A.value,
            main_area_id=area_id,
            status=ThesisTopicStatus.OPEN.value,
        )
        open_double = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Double degree open topic",
            abstract="Double degree abstract",
            modality=ThesisModality.A.value,
            main_area_id=area_id,
            status=ThesisTopicStatus.OPEN.value,
        )
        thesis_a_topic = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Base A thesis topic",
            abstract="Base A thesis abstract",
            modality=ThesisModality.A.value,
            main_area_id=area_id,
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        thesis_double_topic = ThesisTopic(
            owner_teacher_id=owner.id,
            title="Double degree thesis topic",
            abstract="Double degree thesis abstract",
            modality=ThesisModality.A.value,
            main_area_id=area_id,
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        session.add_all([open_a, open_double, thesis_a_topic, thesis_double_topic])
        session.flush()
        session.add_all(
            [
                ThesisTopicDegree(topic_id=open_a.id, degree_id=degree_a_id),
                ThesisTopicDegree(topic_id=open_double.id, degree_id=double_id),
                ThesisTopicDegree(topic_id=thesis_a_topic.id, degree_id=degree_a_id),
                ThesisTopicDegree(topic_id=thesis_double_topic.id, degree_id=double_id),
            ]
        )

        thesis_a = Thesis(
            student_id=student.id,
            source_topic_id=thesis_a_topic.id,
            degree_id=degree_a_id,
            title=thesis_a_topic.title,
            abstract=thesis_a_topic.abstract,
            modality=ThesisModality.A.value,
            main_area_id=area_id,
            credits=12,
            status=ThesisStatus.DRAFT.value,
        )
        thesis_double = Thesis(
            student_id=student.id,
            source_topic_id=thesis_double_topic.id,
            degree_id=double_id,
            title=thesis_double_topic.title,
            abstract=thesis_double_topic.abstract,
            modality=ThesisModality.A.value,
            main_area_id=area_id,
            credits=24,
            status=ThesisStatus.DRAFT.value,
        )
        session.add_all([thesis_a, thesis_double])
        session.flush()
        session.add_all(
            [
                ThesisDegree(
                    thesis_id=thesis_a.id,
                    degree_id=degree_a_id,
                    kind=ThesisDegreeKind.PRIMARY.value,
                    code="SC-A",
                    name="Scope base A",
                    level=DegreeLevel.UNDERGRADUATE.value,
                    tfe_credits=12,
                ),
                ThesisDegree(
                    thesis_id=thesis_double.id,
                    degree_id=double_id,
                    kind=ThesisDegreeKind.PRIMARY.value,
                    code="SC-DDST",
                    name="Scope double degree",
                    level=DegreeLevel.UNDERGRADUATE.value,
                    tfe_credits=24,
                ),
                ThesisDegree(
                    thesis_id=thesis_double.id,
                    degree_id=degree_a_id,
                    kind=ThesisDegreeKind.BASE.value,
                    code="SC-A",
                    name="Scope base A",
                    level=DegreeLevel.UNDERGRADUATE.value,
                    tfe_credits=12,
                ),
                ThesisDegree(
                    thesis_id=thesis_double.id,
                    degree_id=degree_b_id,
                    kind=ThesisDegreeKind.BASE.value,
                    code="SC-B",
                    name="Scope base B",
                    level=DegreeLevel.UNDERGRADUATE.value,
                    tfe_credits=12,
                ),
            ]
        )
        degree_a_id = base_a.id
        double_id = double.id
        thesis_a_id = thesis_a.id
        thesis_double_id = thesis_double.id

    set_role_scopes(
        database,
        email=base_coordinator_email,
        role=Role.DEGREE_COORDINATOR,
        degree_ids=(degree_a_id,),
    )
    set_role_scopes(
        database,
        email=double_coordinator_email,
        role=Role.DEGREE_COORDINATOR,
        degree_ids=(double_id,),
    )
    set_role_scopes(
        database,
        email=combined_coordinator_email,
        role=Role.DEGREE_COORDINATOR,
        degree_ids=(degree_a_id, double_id),
    )

    base_client = TestClient(app)
    with base_client:
        login(base_client, base_coordinator_email, "Scope-Base-2026!Aa")
        topics = base_client.get("/api/v1/tfe-overview/topics")
        assert topics.status_code == 200, topics.text
        assert {item["title"] for item in topics.json()["items"]} == {"Base A open topic"}
        theses = base_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL"},
        )
        assert theses.status_code == 200, theses.text
        assert {item["id"] for item in theses.json()["items"]} == {thesis_a_id}
        denied = base_client.get(f"/api/v1/theses/{thesis_double_id}")
        assert denied.status_code == 403

    double_client = TestClient(app)
    with double_client:
        login(double_client, double_coordinator_email, "Scope-Double-2026!Aa")
        topics = double_client.get("/api/v1/tfe-overview/topics")
        assert topics.status_code == 200, topics.text
        assert {item["title"] for item in topics.json()["items"]} == {"Double degree open topic"}
        theses = double_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL"},
        )
        assert theses.status_code == 200, theses.text
        assert {item["id"] for item in theses.json()["items"]} == {thesis_double_id}
        detail = double_client.get(f"/api/v1/theses/{thesis_double_id}")
        assert detail.status_code == 200, detail.text

    combined_client = TestClient(app)
    with combined_client:
        login(combined_client, combined_coordinator_email, "Scope-Both-2026!Aa")
        topics = combined_client.get("/api/v1/tfe-overview/topics")
        assert topics.status_code == 200, topics.text
        assert {item["title"] for item in topics.json()["items"]} == {
            "Base A open topic",
            "Double degree open topic",
        }
        theses = combined_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL"},
        )
        assert theses.status_code == 200, theses.text
        assert {item["id"] for item in theses.json()["items"]} == {
            thesis_a_id,
            thesis_double_id,
        }
