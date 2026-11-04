"""API tests for topic lifecycle and confidentiality."""

from __future__ import annotations

import json
from typing import cast

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.identity.roles import Role
from backend.modules.notifications.models import OutboxEvent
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
        options = teacher.get("/api/v1/topics/form-options")
        assert options.status_code == 200, options.text
        assert options.json()["current_teacher_id"]
        assert options.json()["degrees"][0]["code"] == "TOPIC-DEG"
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
        events = [
            (
                str(json.loads(event.payload_json)["template_key"]),
                str(json.loads(event.payload_json)["recipient"]),
            )
            for event in session.scalars(select(OutboxEvent)).all()
        ]
    assert ("confidentiality-requested", vice_email) in events
    assert ("confidentiality-approved", teacher_email) in events
    assert "confidentiality-decided" not in {template for template, _ in events}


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
        student.registrar_user_id = "REG-REQUEST-1"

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
        own_requests = student_client.get(
            "/api/v1/topic-requests",
            params={"workspace": "STUDENT"},
        )
        assert own_requests.status_code == 200, own_requests.text
        assert own_requests.json()["total"] == 1
        assert (
            student_client.get(
                "/api/v1/topic-requests",
                params={"workspace": "TEACHER"},
            ).status_code
            == 403
        )

    with teacher_client:
        inbox = teacher_client.get(
            "/api/v1/topic-requests",
            params={"topic_id": topic_id, "workspace": "TEACHER"},
        )
        assert inbox.status_code == 200, inbox.text
        assert inbox.json()["items"][0]["student_name"]
        assert (
            teacher_client.get(
                "/api/v1/topic-requests",
                params={"workspace": "STUDENT"},
            ).status_code
            == 403
        )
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

    with teacher_client:
        teacher_first = teacher_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(teacher_client),
        )
        assert teacher_first.status_code == 200, teacher_first.text
        assert teacher_first.json()["status"] == "DRAFT"
        assert teacher_first.json()["agreement"]["approver_accepted_at"]
        teacher_withdrawn = teacher_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/withdraw",
            headers=csrf(teacher_client),
        )
        assert teacher_withdrawn.status_code == 200, teacher_withdrawn.text
        assert teacher_withdrawn.json()["agreement"]["approver_accepted_at"] is None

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
        assert teacher_acceptance.json()["status"] == "PENDING_REGISTRAR_INSCRIPTION"
        assert teacher_acceptance.json()["agreement"]["approver_accepted_at"]

    year = admin.post(
        "/api/v1/academic-years",
        headers=headers,
        json={
            "code": "2026-2027",
            "name": "Academic year 2026-2027",
            "starts_on": "2026-09-01",
            "ends_on": "2027-08-31",
        },
    )
    assert year.status_code == 201, year.text
    year_id = year.json()["id"]
    clerk_email = "request.clerk@example.com"
    create_account(
        database,
        email=clerk_email,
        password="Clerk-Request-2026!Aa",
        roles=(Role.CLERK_PLAIN,),
    )

    clerk_client = TestClient(admin.app)
    with clerk_client:
        login(clerk_client, clerk_email, "Clerk-Request-2026!Aa")
        tasks = clerk_client.get("/api/v1/registrar/tasks")
        assert tasks.status_code == 200, tasks.text
        assert tasks.json()["total"] == 1
        task = tasks.json()["items"][0]
        assert task["status"] == "PENDING"
        assert task["student_registrar_user_id"] == "REG-REQUEST-1"
        assert task["degree_codes"] == ["TOPIC-DEG"]
        completed = clerk_client.post(
            f"/api/v1/registrar/tasks/{task['id']}/complete",
            headers=csrf(clerk_client),
            json={
                "outcome": "CONFIRMED",
                "academic_year_id": year_id,
                "external_reference": "REG-INSC-1",
                "notes": "Confirmed in the registrar application.",
                "version": task["version"],
            },
        )
        assert completed.status_code == 200, completed.text
        result = completed.json()
        assert result["status"] == "COMPLETED"
        assert result["thesis_status"] == "INSCRIBED"
        assert result["external_reference"] == "REG-INSC-1"
        assert result["events"][0]["status"] == "APPLIED"
        duplicate = clerk_client.post(
            f"/api/v1/registrar/tasks/{task['id']}/complete",
            headers=csrf(clerk_client),
            json={
                "outcome": "CONFIRMED",
                "academic_year_id": year_id,
                "external_reference": "REG-INSC-1",
                "notes": "Confirmed in the registrar application.",
                "version": task["version"],
            },
        )
        assert duplicate.status_code == 200, duplicate.text
        assert len(duplicate.json()["events"]) == 1

    with student_client:
        login(student_client, student_email, "Student-Request-2026!Aa")
        inscribed = student_client.get(f"/api/v1/theses/{thesis_id}")
        assert inscribed.status_code == 200, inscribed.text
        assert inscribed.json()["status"] == "INSCRIBED"
        assert inscribed.json()["registrar_reference"] == "REG-INSC-1"

    with database.read_session() as session:
        events = [
            (
                str(json.loads(event.payload_json)["template_key"]),
                str(json.loads(event.payload_json)["recipient"]),
            )
            for event in session.scalars(select(OutboxEvent)).all()
        ]
    templates = {template for template, _ in events}
    assert {
        "topic-request-received",
        "topic-request-accepted",
        "agreement-advisor-accepted",
        "agreement-advisor-withdrawn",
        "agreement-student-accepted",
        "agreement-student-withdrawn",
        "thesis-agreed",
        "registrar-inscription-confirmed",
    }.issubset(templates)
    assert "topic-opened" not in templates
    assert "agreement-ready" not in templates
    assert ("topic-request-received", teacher_email) in events
    assert ("topic-request-accepted", student_email) in events
    assert ("agreement-advisor-accepted", student_email) in events
    assert ("agreement-advisor-withdrawn", student_email) in events
    assert ("agreement-student-accepted", teacher_email) in events
    assert ("agreement-student-withdrawn", teacher_email) in events
    assert ("thesis-agreed", student_email) in events
    assert ("thesis-agreed", teacher_email) not in events
    assert ("registrar-inscription-confirmed", student_email) in events
    assert ("registrar-inscription-confirmed", teacher_email) in events


def test_topic_disable_notifies_pending_student_but_not_teacher(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_id, area_id = _create_reference_data(admin, headers)
    teacher_email = "disable.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-Disable-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
    student_email = "disable.student@example.com"
    create_account(
        database,
        email=student_email,
        password="Student-Disable-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        student.degree_id = degree_id
        student.registrar_user_id = "REG-DISABLE-1"

    teacher_client = TestClient(admin.app)
    with teacher_client:
        login(teacher_client, teacher_email, "Teacher-Disable-2026!Aa")
        created = teacher_client.post(
            "/api/v1/topics",
            headers=csrf(teacher_client),
            json={
                "title": "Disable topic",
                "abstract": "A topic that will be disabled.",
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
        login(student_client, student_email, "Student-Disable-2026!Aa")
        requested = student_client.post(
            f"/api/v1/topics/{topic_id}/requests",
            headers=csrf(student_client),
        )
        assert requested.status_code == 201, requested.text

    with teacher_client:
        disabled = teacher_client.post(
            f"/api/v1/topics/{topic_id}/disable",
            headers=csrf(teacher_client),
        )
        assert disabled.status_code == 200, disabled.text
        assert disabled.json()["status"] == "DRAFT"

    with database.read_session() as session:
        events = [
            (
                str(json.loads(event.payload_json)["template_key"]),
                str(json.loads(event.payload_json)["recipient"]),
            )
            for event in session.scalars(select(OutboxEvent)).all()
        ]
    assert ("topic-request-cancelled", student_email) in events
    assert ("topic-returned-to-draft", teacher_email) not in events


def test_coadvisor_has_read_only_topic_access(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_id, area_id = _create_reference_data(admin, headers)
    owner_email = "coadvisor.owner@example.com"
    coadvisor_email = "coadvisor.viewer@example.com"
    create_account(
        database,
        email=owner_email,
        password="Teacher-Owner-2026!Aa",
        roles=(Role.TEACHER,),
    )
    create_account(
        database,
        email=coadvisor_email,
        password="Teacher-Co-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        owner = session.query(Teacher).filter(Teacher.person.has(email=owner_email)).one()
        coadvisor = session.query(Teacher).filter(Teacher.person.has(email=coadvisor_email)).one()
        session.add(TeacherDegree(teacher_id=owner.id, degree_id=degree_id))
        session.add(TeacherDegree(teacher_id=coadvisor.id, degree_id=degree_id))
        coadvisor_id = coadvisor.id

    owner_client = TestClient(admin.app)
    with owner_client:
        login(owner_client, owner_email, "Teacher-Owner-2026!Aa")
        created = owner_client.post(
            "/api/v1/topics",
            headers=csrf(owner_client),
            json={
                "title": "Co-advisor topic",
                "abstract": "A co-advisor topic.",
                "modality": "A",
                "main_area_id": area_id,
                "degree_ids": [degree_id],
                "coadvisor_teacher_id": coadvisor_id,
            },
        )
        assert created.status_code == 201, created.text
        topic_id = created.json()["id"]
        opened = owner_client.post(
            f"/api/v1/topics/{topic_id}/open",
            headers=csrf(owner_client),
        )
        assert opened.status_code == 200, opened.text

    coadvisor_client = TestClient(admin.app)
    with coadvisor_client:
        login(coadvisor_client, coadvisor_email, "Teacher-Co-2026!Aa")
        listed = coadvisor_client.get("/api/v1/topics")
        assert listed.status_code == 200, listed.text
        assert listed.json()["total"] == 1
        detail = coadvisor_client.get(f"/api/v1/topics/{topic_id}")
        assert detail.status_code == 200, detail.text
        forbidden = coadvisor_client.post(
            f"/api/v1/topics/{topic_id}/disable",
            headers=csrf(coadvisor_client),
        )
        assert forbidden.status_code == 403

    with database.read_session() as session:
        events = [
            (
                str(json.loads(event.payload_json)["template_key"]),
                str(json.loads(event.payload_json)["recipient"]),
            )
            for event in session.scalars(select(OutboxEvent)).all()
        ]
    assert ("coadvisor-assigned", coadvisor_email) in events
    assert ("coadvisor-topic-opened", coadvisor_email) in events
    assert ("coadvisor-assigned", owner_email) not in events
    assert ("coadvisor-topic-opened", owner_email) not in events


def test_student_with_assigned_thesis_cannot_request_another_topic(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_id, area_id = _create_reference_data(admin, headers)
    teacher_email = "assigned.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-Assigned-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
    student_email = "assigned.student@example.com"
    create_account(
        database,
        email=student_email,
        password="Student-Assigned-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        student.degree_id = degree_id
        student.registrar_user_id = "REG-ASSIGNED-1"

    teacher_client = TestClient(admin.app)
    with teacher_client:
        login(teacher_client, teacher_email, "Teacher-Assigned-2026!Aa")
        topic_ids: list[str] = []
        for title in ("First assigned topic", "Second open topic"):
            created = teacher_client.post(
                "/api/v1/topics",
                headers=csrf(teacher_client),
                json={
                    "title": title,
                    "abstract": f"{title} abstract.",
                    "modality": "A",
                    "main_area_id": area_id,
                    "degree_ids": [degree_id],
                },
            )
            assert created.status_code == 201, created.text
            topic_id = created.json()["id"]
            topic_ids.append(topic_id)
            opened = teacher_client.post(
                f"/api/v1/topics/{topic_id}/open",
                headers=csrf(teacher_client),
            )
            assert opened.status_code == 200, opened.text

    student_client = TestClient(admin.app)
    with student_client:
        login(student_client, student_email, "Student-Assigned-2026!Aa")
        first = student_client.post(
            f"/api/v1/topics/{topic_ids[0]}/requests",
            headers=csrf(student_client),
        )
        assert first.status_code == 201, first.text
        request_id = first.json()["id"]

    with teacher_client:
        accepted = teacher_client.post(
            f"/api/v1/topic-requests/{request_id}/accept",
            headers=csrf(teacher_client),
        )
        assert accepted.status_code == 200, accepted.text

    with student_client:
        second = student_client.post(
            f"/api/v1/topics/{topic_ids[1]}/requests",
            headers=csrf(student_client),
        )
        assert second.status_code == 409, second.text


def test_double_degree_flow_reaches_registrar_inscription(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    base_one_id, area_id = _create_reference_data(admin, headers)
    base_two = admin.post(
        "/api/v1/degrees",
        headers=headers,
        json={
            "code": "DD-BASE-2",
            "name": "Double base two",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    assert base_two.status_code == 201, base_two.text
    base_two_id = base_two.json()["id"]
    double = admin.post(
        "/api/v1/degrees",
        headers=headers,
        json={
            "code": "DD-DOUBLE",
            "name": "Double degree",
            "level": "UNDERGRADUATE",
            "kind": "DOUBLE",
            "base_degree_ids": [base_one_id, base_two_id],
        },
    )
    assert double.status_code == 201, double.text
    double_id = double.json()["id"]

    teacher_email = "dd.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-DD-2026!Aa",
        roles=(Role.TEACHER,),
    )
    coadvisor_email = "dd.coadvisor@example.com"
    create_account(
        database,
        email=coadvisor_email,
        password="Teacher-DD-Co-2026!Aa",
        roles=(Role.TEACHER,),
    )
    student_email = "dd.student@example.com"
    create_account(
        database,
        email=student_email,
        password="Student-DD-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=base_one_id))
        coadvisor = session.query(Teacher).filter(Teacher.person.has(email=coadvisor_email)).one()
        session.add(TeacherDegree(teacher_id=coadvisor.id, degree_id=base_two_id))
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        student.degree_id = double_id
        student.registrar_user_id = "REG-DD-1"
        coadvisor_id = coadvisor.id

    teacher_client = TestClient(admin.app)
    with teacher_client:
        login(teacher_client, teacher_email, "Teacher-DD-2026!Aa")
        options = teacher_client.get("/api/v1/topics/form-options")
        assert options.status_code == 200, options.text
        assert any(item["id"] == double_id for item in options.json()["degrees"])
        created = teacher_client.post(
            "/api/v1/topics",
            headers=csrf(teacher_client),
            json={
                "title": "DDST topic",
                "abstract": "A double-degree topic.",
                "modality": "A",
                "main_area_id": area_id,
                "degree_ids": [double_id],
                "coadvisor_teacher_id": coadvisor_id,
            },
        )
        assert created.status_code == 201, created.text
        topic_id = created.json()["id"]
        assert created.json()["coadvisor"]["teacher_id"] == coadvisor_id
        opened = teacher_client.post(
            f"/api/v1/topics/{topic_id}/open",
            headers=csrf(teacher_client),
        )
        assert opened.status_code == 200, opened.text

    coadvisor_client = TestClient(admin.app)
    with coadvisor_client:
        login(coadvisor_client, coadvisor_email, "Teacher-DD-Co-2026!Aa")
        coadvised = coadvisor_client.get("/api/v1/topics")
        assert coadvised.status_code == 200, coadvised.text
        assert coadvised.json()["total"] == 1
        forbidden = coadvisor_client.post(
            f"/api/v1/topics/{topic_id}/disable",
            headers=csrf(coadvisor_client),
        )
        assert forbidden.status_code == 403

    student_client = TestClient(admin.app)
    with student_client:
        login(student_client, student_email, "Student-DD-2026!Aa")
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
        accepted = teacher_client.post(
            f"/api/v1/topic-requests/{request_id}/accept",
            headers=csrf(teacher_client),
        )
        assert accepted.status_code == 200, accepted.text
        thesis = accepted.json()
        thesis_id = thesis["id"]
        assert thesis["credits"] == 24
        assert {degree["code"] for degree in thesis["degrees"]} == {
            "TOPIC-DEG",
            "DD-BASE-2",
            "DD-DOUBLE",
        }

    with student_client:
        login(student_client, student_email, "Student-DD-2026!Aa")
        student_accept = student_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(student_client),
        )
        assert student_accept.status_code == 200, student_accept.text
        assert student_accept.json()["status"] == "DRAFT"

    with teacher_client:
        teacher_accept = teacher_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(teacher_client),
        )
        assert teacher_accept.status_code == 200, teacher_accept.text
        assert teacher_accept.json()["status"] == "PENDING_REGISTRAR_INSCRIPTION"

    year = admin.post(
        "/api/v1/academic-years",
        headers=headers,
        json={
            "code": "DD-YEAR",
            "name": "Double degree year",
            "starts_on": "2026-09-01",
            "ends_on": "2027-08-31",
        },
    )
    assert year.status_code == 201, year.text
    clerk_email = "dd.clerk@example.com"
    create_account(
        database,
        email=clerk_email,
        password="Clerk-DD-2026!Aa",
        roles=(Role.CLERK_PLAIN,),
    )
    clerk_client = TestClient(admin.app)
    with clerk_client:
        login(clerk_client, clerk_email, "Clerk-DD-2026!Aa")
        tasks = clerk_client.get("/api/v1/registrar/tasks")
        assert tasks.status_code == 200, tasks.text
        task = tasks.json()["items"][0]
        completed = clerk_client.post(
            f"/api/v1/registrar/tasks/{task['id']}/complete",
            headers=csrf(clerk_client),
            json={
                "outcome": "CONFIRMED",
                "academic_year_id": year.json()["id"],
                "external_reference": "REG-DD-INSC-1",
                "version": task["version"],
            },
        )
        assert completed.status_code == 200, completed.text
        assert completed.json()["thesis_status"] == "INSCRIBED"

    with database.read_session() as session:
        from backend.modules.theses.models import Thesis

        thesis = session.get(Thesis, thesis_id)
        assert thesis is not None
        assert thesis.status == "INSCRIBED"
        assert thesis.registrar_reference == "REG-DD-INSC-1"
