"""API tests for topic lifecycle and confidentiality."""

from __future__ import annotations

import json
from typing import cast

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.identity.roles import Role
from backend.modules.notifications.models import OutboxEvent
from backend.modules.people.models import Person, Student, Teacher, TeacherDegree
from backend.modules.theses.models import ThesisAgreement
from backend.platform.db import Database
from backend.shared.domain import RecordStatus
from tests.api import csrf_headers as csrf
from tests.api import login
from tests.support import create_account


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
        assert "embargo_until" not in decided.json()["confidentiality"]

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
    other_student_email = "request.other@example.com"
    create_account(
        database,
        email=other_student_email,
        password="Student-Other-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        other_student = (
            session.query(Student).filter(Student.person.has(email=other_student_email)).one()
        )
        other_student.degree_id = degree_id
        other_student.registrar_user_id = "REG-REQUEST-2"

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

    other_student_client = TestClient(admin.app)
    with other_student_client:
        login(other_student_client, other_student_email, "Student-Other-2026!Aa")
        other_requested = other_student_client.post(
            f"/api/v1/topics/{topic_id}/requests",
            headers=csrf(other_student_client),
        )
        assert other_requested.status_code == 201, other_requested.text
        other_request_id = other_requested.json()["id"]

    with teacher_client:
        inbox = teacher_client.get(
            "/api/v1/topic-requests",
            params={"topic_id": topic_id, "workspace": "TEACHER"},
        )
        assert inbox.status_code == 200, inbox.text
        assert inbox.json()["total"] == 2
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
        assert thesis["agreement"]["approver_accepted_at"] == thesis["created_at"]
        assert thesis["agreement"]["approver_accepted_by_user_id"]
        thesis_id = thesis["id"]
        owner_withdraw = teacher_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/withdraw",
            headers=csrf(teacher_client),
        )
        assert owner_withdraw.status_code == 403, owner_withdraw.text
        assigned_topic = next(
            item
            for item in teacher_client.get("/api/v1/topics").json()["items"]
            if item["id"] == topic_id
        )
        assert assigned_topic["status"] == "ASSIGNED"
        assert assigned_topic["thesis"]["id"] == thesis_id
        assert assigned_topic["thesis"]["student_name"] == "request.student User"
        assert assigned_topic["thesis"]["degree_codes"] == ["TOPIC-DEG"]
        assert assigned_topic["thesis"]["status"] == "DRAFT"
        assert assigned_topic["thesis"]["registrar_confirmed_at"] is None
        assert assigned_topic["thesis"]["registrar_rejection_reason"] is None
        progress = teacher_client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "MINE"},
        )
        assert progress.status_code == 200, progress.text
        assert progress.json()["items"][0]["your_role"] == "ADVISOR"
        assert progress.json()["items"][0]["approver_accepted_at"] is not None
        assert progress.json()["items"][0]["student_accepted_at"] is None
        thesis_detail = teacher_client.get(f"/api/v1/theses/{thesis_id}")
        assert thesis_detail.status_code == 200, thesis_detail.text
        assert thesis_detail.json()["your_role"] == {"role": "ADVISOR", "can_act": True}

    with other_student_client:
        other_requests = other_student_client.get(
            "/api/v1/topic-requests",
            params={"workspace": "STUDENT"},
        )
        assert other_requests.status_code == 200, other_requests.text
        assert other_requests.json()["total"] == 1
        assert other_requests.json()["items"][0]["id"] == other_request_id
        assert other_requests.json()["items"][0]["status"] == "CANCELLED"
        assert other_requests.json()["items"][0]["closed_reason"] == "TOPIC_ASSIGNED_OTHER"
        assert other_requests.json()["items"][0]["topic_status"] == "ASSIGNED"
        assert other_requests.json()["items"][0]["thesis_id"] is None

    with database.write_session() as session:
        agreement = session.query(ThesisAgreement).filter_by(thesis_id=thesis_id).one()
        agreement.approver_accepted_at = None
        agreement.approver_accepted_by_user_id = None
        agreement.approver_accepted_thesis_version = None

    with student_client:
        login(student_client, student_email, "Student-Request-2026!Aa")
        student_acceptance = student_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(student_client),
        )
        assert student_acceptance.status_code == 200, student_acceptance.text
        assert student_acceptance.json()["status"] == "PENDING_REGISTRAR_INSCRIPTION"
        assert student_acceptance.json()["agreement"]["student_accepted_at"]
        assert student_acceptance.json()["agreement"]["student_accepted_thesis_version"] == 1
        assert (
            student_acceptance.json()["agreement"]["approver_accepted_at"]
            == student_acceptance.json()["created_at"]
        )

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
        assert task["degree_code"] == "TOPIC-DEG"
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
        assert inscribed.json()["registrar_confirmed_at"] is not None

    with teacher_client:
        inscribed_topic = next(
            item
            for item in teacher_client.get("/api/v1/topics").json()["items"]
            if item["id"] == topic_id
        )
        assert inscribed_topic["thesis"]["status"] == "INSCRIBED"
        assert inscribed_topic["thesis"]["registrar_reference"] == "REG-INSC-1"
        assert inscribed_topic["thesis"]["registrar_confirmed_at"] is not None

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
        "topic-request-assigned-other",
        "thesis-agreed",
        "registrar-inscription-confirmed",
    }.issubset(templates)
    assert "topic-opened" not in templates
    assert "agreement-ready" not in templates
    assert "agreement-advisor-accepted" not in templates
    assert "agreement-advisor-withdrawn" not in templates
    assert "agreement-student-accepted" not in templates
    assert "agreement-student-withdrawn" not in templates
    assert ("topic-request-received", teacher_email) in events
    assert ("topic-request-accepted", student_email) in events
    assert ("topic-request-assigned-other", other_student_email) in events
    assert ("topic-request-assigned-other", student_email) not in events
    assert ("thesis-agreed", teacher_email) in events
    assert ("thesis-agreed", student_email) not in events
    assert ("registrar-inscription-confirmed", student_email) in events
    assert ("registrar-inscription-confirmed", teacher_email) in events


def test_student_draft_rejection_deletes_thesis_and_reopens_topic(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_id, area_id = _create_reference_data(admin, headers)
    teacher_email = "reject.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-Reject-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
    student_email = "reject.student@example.com"
    create_account(
        database,
        email=student_email,
        password="Student-Reject-2026!Aa",
        roles=(Role.STUDENT,),
    )
    other_email = "reject.other@example.com"
    create_account(
        database,
        email=other_email,
        password="Student-Reject-Other-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        student.degree_id = degree_id
        student.registrar_user_id = "REG-REJECT-1"
        other = session.query(Student).filter(Student.person.has(email=other_email)).one()
        other.degree_id = degree_id
        other.registrar_user_id = "REG-REJECT-2"

    teacher_client = TestClient(admin.app)
    with teacher_client:
        login(teacher_client, teacher_email, "Teacher-Reject-2026!Aa")
        created = teacher_client.post(
            "/api/v1/topics",
            headers=csrf(teacher_client),
            json={
                "title": "Rejectable topic",
                "abstract": "A topic whose draft thesis can be rejected.",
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
        login(student_client, student_email, "Student-Reject-2026!Aa")
        requested = student_client.post(
            f"/api/v1/topics/{topic_id}/requests",
            headers=csrf(student_client),
        )
        assert requested.status_code == 201, requested.text
        request_id = requested.json()["id"]

    other_client = TestClient(admin.app)
    with other_client:
        login(other_client, other_email, "Student-Reject-Other-2026!Aa")
        other_requested = other_client.post(
            f"/api/v1/topics/{topic_id}/requests",
            headers=csrf(other_client),
        )
        assert other_requested.status_code == 201, other_requested.text
        other_request_id = other_requested.json()["id"]

    with teacher_client:
        accepted = teacher_client.post(
            f"/api/v1/topic-requests/{request_id}/accept",
            headers=csrf(teacher_client),
        )
        assert accepted.status_code == 200, accepted.text
        thesis = accepted.json()
        thesis_id = thesis["id"]
        assert thesis["agreement"]["approver_accepted_at"] == thesis["created_at"]

    with other_client:
        pending = other_client.get(
            "/api/v1/topic-requests",
            params={"workspace": "STUDENT"},
        )
        assert pending.status_code == 200, pending.text
        assert pending.json()["items"][0]["status"] == "CANCELLED"
        assert pending.json()["items"][0]["closed_reason"] == "TOPIC_ASSIGNED_OTHER"
        assert pending.json()["items"][0]["topic_status"] == "ASSIGNED"

    with student_client:
        rejected = student_client.post(
            f"/api/v1/theses/{thesis_id}/reject",
            headers=csrf(student_client),
        )
        assert rejected.status_code == 204, rejected.text
        assert student_client.get(f"/api/v1/theses/{thesis_id}").status_code == 404
        own_requests = student_client.get(
            "/api/v1/topic-requests",
            params={"workspace": "STUDENT"},
        )
        assert own_requests.status_code == 200, own_requests.text
        assert own_requests.json()["total"] == 1
        assert own_requests.json()["items"][0]["status"] == "REJECTED"
        assert own_requests.json()["items"][0]["thesis_id"] is None
        reopened = student_client.get(f"/api/v1/topics/{topic_id}")
        assert reopened.status_code == 200, reopened.text
        assert reopened.json()["status"] == "OPEN"
        duplicate = student_client.post(
            f"/api/v1/topics/{topic_id}/requests",
            headers=csrf(student_client),
        )
        assert duplicate.status_code == 409, duplicate.text

    with other_client:
        closed = other_client.get(
            "/api/v1/topic-requests",
            params={"workspace": "STUDENT"},
        )
        assert closed.status_code == 200, closed.text
        assert closed.json()["items"][0]["status"] == "CANCELLED"
        assert closed.json()["items"][0]["closed_reason"] == "TOPIC_ASSIGNED_OTHER"
        assert closed.json()["items"][0]["topic_status"] == "OPEN"
        reapplied = other_client.post(
            f"/api/v1/topics/{topic_id}/requests",
            headers=csrf(other_client),
        )
        assert reapplied.status_code == 201, reapplied.text
        assert reapplied.json()["id"] == other_request_id
        assert reapplied.json()["status"] == "PENDING"
        assert reapplied.json()["closed_reason"] is None

    with teacher_client:
        accepted_other = teacher_client.post(
            f"/api/v1/topic-requests/{other_request_id}/accept",
            headers=csrf(teacher_client),
        )
        assert accepted_other.status_code == 200, accepted_other.text
        replacement = accepted_other.json()
        assert replacement["status"] == "DRAFT"
        assert replacement["source_topic_id"] == topic_id
        assert replacement["agreement"]["approver_accepted_at"] == replacement["created_at"]

    with database.read_session() as session:
        events = [
            (
                str(json.loads(event.payload_json)["template_key"]),
                str(json.loads(event.payload_json)["recipient"]),
            )
            for event in session.scalars(select(OutboxEvent)).all()
        ]
    assert ("thesis-draft-rejected", teacher_email) in events
    assert ("thesis-draft-rejected", student_email) not in events
    assert ("topic-request-reopened", other_email) in events
    assert ("topic-request-reopened", student_email) not in events


def test_student_can_withdraw_pending_request(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_id, area_id = _create_reference_data(admin, headers)
    teacher_email = "withdraw.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-Withdraw-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
    student_email = "withdraw.student@example.com"
    create_account(
        database,
        email=student_email,
        password="Student-Withdraw-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        student.degree_id = degree_id
        student.registrar_user_id = "REG-WITHDRAW-1"

    teacher_client = TestClient(admin.app)
    with teacher_client:
        login(teacher_client, teacher_email, "Teacher-Withdraw-2026!Aa")
        topic_ids: list[str] = []
        for title in ("Withdrawable topic", "Alternative topic"):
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
        login(student_client, student_email, "Student-Withdraw-2026!Aa")
        requested = student_client.post(
            f"/api/v1/topics/{topic_ids[0]}/requests",
            headers=csrf(student_client),
        )
        assert requested.status_code == 201, requested.text
        request_id = requested.json()["id"]
        withdrawn = student_client.post(
            f"/api/v1/topic-requests/{request_id}/withdraw",
            headers=csrf(student_client),
        )
        assert withdrawn.status_code == 200, withdrawn.text
        assert withdrawn.json()["status"] == "CANCELLED"
        repeat = student_client.post(
            f"/api/v1/topic-requests/{request_id}/withdraw",
            headers=csrf(student_client),
        )
        assert repeat.status_code == 409, repeat.text
        same_topic = student_client.post(
            f"/api/v1/topics/{topic_ids[0]}/requests",
            headers=csrf(student_client),
        )
        assert same_topic.status_code == 409, same_topic.text
        alternative = student_client.post(
            f"/api/v1/topics/{topic_ids[1]}/requests",
            headers=csrf(student_client),
        )
        assert alternative.status_code == 201, alternative.text

    with database.read_session() as session:
        events = [
            (
                str(json.loads(event.payload_json)["template_key"]),
                str(json.loads(event.payload_json)["recipient"]),
            )
            for event in session.scalars(select(OutboxEvent)).all()
        ]
    assert ("topic-request-withdrawn", teacher_email) in events
    assert ("topic-request-withdrawn", student_email) not in events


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
        updated = owner_client.patch(
            f"/api/v1/topics/{topic_id}",
            headers=csrf(owner_client),
            json={"title": "Updated co-advisor topic", "version": created.json()["version"]},
        )
        assert updated.status_code == 200, updated.text
        with database.read_session() as session:
            pre_open = [
                json.loads(event.payload_json)
                for event in session.scalars(select(OutboxEvent)).all()
            ]
        assert not {
            "coadvisor-assigned",
            "coadvisor-topic-opened",
            "external-advisor-added",
            "external-advisor-topic-opened",
        }.intersection(payload["template_key"] for payload in pre_open)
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
        owner = session.query(Teacher).filter(Teacher.person.has(email=owner_email)).one()
        owner_name = owner.person.display_name
        payloads = [
            json.loads(event.payload_json) for event in session.scalars(select(OutboxEvent)).all()
        ]
    events = [(str(payload["template_key"]), str(payload["recipient"])) for payload in payloads]
    assert ("coadvisor-assigned", coadvisor_email) not in events
    assert ("coadvisor-topic-opened", coadvisor_email) in events
    assert ("coadvisor-topic-opened", owner_email) not in events
    opened = next(
        payload for payload in payloads if payload["template_key"] == "coadvisor-topic-opened"
    )
    assert opened["variables"]["title"] == "Updated co-advisor topic"
    assert opened["variables"]["advisor"] == owner_name
    assert "TOPIC-DEG" in opened["variables"]["degrees"]
    assert "Topic degree" in opened["variables"]["degrees"]


def test_external_advisor_notified_only_when_modality_b_topic_opens(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_id, area_id = _create_reference_data(admin, headers)
    external_email = "external.advisor@example.com"
    external = admin.post(
        "/api/v1/external-persons",
        headers=headers,
        json={
            "first_name": "Elena",
            "last_name": "Bosch",
            "email": external_email,
            "organisation": "External Labs",
        },
    )
    assert external.status_code == 201, external.text
    external_id = external.json()["id"]
    teacher_email = "external.owner@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-External-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
        teacher_name = teacher.person.display_name

    teacher_client = TestClient(admin.app)
    with teacher_client:
        login(teacher_client, teacher_email, "Teacher-External-2026!Aa")
        created = teacher_client.post(
            "/api/v1/topics",
            headers=csrf(teacher_client),
            json={
                "title": "External topic",
                "abstract": "A modality B topic.",
                "modality": "B",
                "main_area_id": area_id,
                "degree_ids": [degree_id],
                "external_advisor_id": external_id,
            },
        )
        assert created.status_code == 201, created.text
        topic_id = created.json()["id"]
        with database.read_session() as session:
            pre_open = [
                json.loads(event.payload_json)
                for event in session.scalars(select(OutboxEvent)).all()
            ]
        assert not {
            "external-advisor-added",
            "external-advisor-topic-opened",
        }.intersection(payload["template_key"] for payload in pre_open)
        opened = teacher_client.post(
            f"/api/v1/topics/{topic_id}/open",
            headers=csrf(teacher_client),
        )
        assert opened.status_code == 200, opened.text

    with database.read_session() as session:
        payloads = [
            json.loads(event.payload_json) for event in session.scalars(select(OutboxEvent)).all()
        ]
    events = [(str(payload["template_key"]), str(payload["recipient"])) for payload in payloads]
    assert ("external-advisor-added", external_email) not in events
    assert ("external-advisor-topic-opened", external_email) in events
    notification = next(
        payload
        for payload in payloads
        if payload["template_key"] == "external-advisor-topic-opened"
    )
    assert notification["variables"]["title"] == "External topic"
    assert notification["variables"]["tutor"] == teacher_name
    assert "TOPIC-DEG" in notification["variables"]["degrees"]
    assert "Topic degree" in notification["variables"]["degrees"]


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
        # Internal co-advisors may be any active teacher, even when they teach
        # neither base degree of the offered double degree.
        assert (
            session.scalar(select(TeacherDegree).where(TeacherDegree.teacher_id == coadvisor.id))
            is None
        )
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
        assert {degree["code"] for degree in thesis["degrees"]} == {"DD-DOUBLE"}
        assert thesis["agreement"]["approver_accepted_at"]
        assert thesis["agreement"]["student_accepted_at"] is None

    with student_client:
        login(student_client, student_email, "Student-DD-2026!Aa")
        student_accept = student_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(student_client),
        )
        assert student_accept.status_code == 200, student_accept.text
        assert student_accept.json()["status"] == "PENDING_REGISTRAR_INSCRIPTION"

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
        assert task["degree_code"] == "DD-DOUBLE"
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


def test_topic_request_access_blocks_new_requests_but_not_existing_work(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_id, area_id = _create_reference_data(admin, headers)
    teacher_email = "blocked.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password="Teacher-Blocked-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.query(Teacher).filter(Teacher.person.has(email=teacher_email)).one()
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
    student_email = "blocked.student@example.com"
    create_account(
        database,
        email=student_email,
        password="Student-Blocked-2026!Aa",
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        student.degree_id = degree_id
        student.registrar_user_id = "REG-BLOCKED-1"

    teacher_client = TestClient(admin.app)
    with teacher_client:
        login(teacher_client, teacher_email, "Teacher-Blocked-2026!Aa")
        created = teacher_client.post(
            "/api/v1/topics",
            headers=csrf(teacher_client),
            json={
                "title": "Blocked request topic",
                "abstract": "A topic used to test topic-request access.",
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

    blocked = admin.put(
        f"/api/v1/students/{student.id}/topic-request-access",
        headers=headers,
        json={
            "status": "BLOCKED",
            "reason": "Clerk paused new topic requests.",
            "version": 1,
        },
    )
    assert blocked.status_code == 200, blocked.text

    student_client = TestClient(admin.app)
    with student_client:
        login(student_client, student_email, "Student-Blocked-2026!Aa")
        assert student_client.get("/api/v1/topics").status_code == 200
        denied = student_client.post(
            f"/api/v1/topics/{topic_id}/requests",
            headers=csrf(student_client),
        )
        assert denied.status_code == 403, denied.text

    allowed = admin.put(
        f"/api/v1/students/{student.id}/topic-request-access",
        headers=headers,
        json={
            "status": "ALLOWED",
            "reason": "Clerk restored topic requests.",
            "version": blocked.json()["version"],
        },
    )
    assert allowed.status_code == 200, allowed.text

    with student_client:
        requested = student_client.post(
            f"/api/v1/topics/{topic_id}/requests",
            headers=csrf(student_client),
        )
        assert requested.status_code == 201, requested.text
        request_id = requested.json()["id"]

    blocked_again = admin.put(
        f"/api/v1/students/{student.id}/topic-request-access",
        headers=headers,
        json={
            "status": "BLOCKED",
            "reason": "Clerk paused further requests.",
            "version": allowed.json()["version"],
        },
    )
    assert blocked_again.status_code == 200, blocked_again.text

    with teacher_client:
        accepted = teacher_client.post(
            f"/api/v1/topic-requests/{request_id}/accept",
            headers=csrf(teacher_client),
        )
        assert accepted.status_code == 200, accepted.text
        thesis = accepted.json()
        assert thesis["status"] == "DRAFT"
        thesis_id = thesis["id"]

    with student_client:
        agreement = student_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(student_client),
        )
        assert agreement.status_code == 200, agreement.text
        assert agreement.json()["status"] == "PENDING_REGISTRAR_INSCRIPTION"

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
    term = admin.post(
        "/api/v1/terms",
        headers=headers,
        json={
            "academic_year_id": year_id,
            "code": "T1",
            "name": "First term",
            "sequence": 1,
            "starts_on": "2026-09-14",
            "ends_on": "2027-01-31",
            "inscription_deadline": "2027-01-15T23:59:00+00:00",
            "enrolment_opens_at": "2026-09-01T08:00:00+00:00",
            "enrolment_closes_at": "2027-01-31T23:59:00+00:00",
        },
    )
    assert term.status_code == 201, term.text

    clerk_email = "blocked.clerk@example.com"
    create_account(
        database,
        email=clerk_email,
        password="Clerk-Blocked-2026!Aa",
        roles=(Role.CLERK_PLAIN,),
    )
    clerk_client = TestClient(admin.app)
    with clerk_client:
        login(clerk_client, clerk_email, "Clerk-Blocked-2026!Aa")
        task = clerk_client.get("/api/v1/registrar/tasks").json()["items"][0]
        completed = clerk_client.post(
            f"/api/v1/registrar/tasks/{task['id']}/complete",
            headers=csrf(clerk_client),
            json={
                "outcome": "CONFIRMED",
                "academic_year_id": year_id,
                "external_reference": "REG-BLOCKED-INSC-1",
                "version": task["version"],
            },
        )
        assert completed.status_code == 200, completed.text
        assert completed.json()["thesis_status"] == "INSCRIBED"

    candidates = admin.post(
        f"/api/v1/terms/{term.json()['id']}/eligibility-runs",
        headers=headers,
    )
    assert candidates.status_code == 200, candidates.text
    assert thesis_id in {item["thesis_id"] for item in candidates.json()["candidates"]}


def test_topic_advisor_options_search_groups_and_pagination(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    owner_email = "advisor.search.owner@example.com"
    create_account(
        database,
        email=owner_email,
        password="Teacher-Search-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        owner_person = session.scalar(select(Person).where(Person.email == owner_email))
        assert owner_person is not None
        owner_person.first_name = "Owner"
        owner_person.last_name = "Teacher"
    for email, first_name, last_name in (
        ("advisor.search.alice@example.com", "Alice", "Advisor"),
        ("advisor.search.bob@example.com", "Bob", "Colleague"),
    ):
        response = admin.post(
            "/api/v1/teachers",
            headers=headers,
            json={
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
            },
        )
        assert response.status_code == 201, response.text
    external_ids: list[str] = []
    for first_name, last_name, organisation in (
        ("Clara", "External", "Northwind Labs"),
        ("David", "Partner", "Contoso Research"),
    ):
        response = admin.post(
            "/api/v1/external-persons",
            headers=headers,
            json={
                "first_name": first_name,
                "last_name": last_name,
                "email": f"{first_name.lower()}.{last_name.lower()}@example.org",
                "organisation": organisation,
            },
        )
        assert response.status_code == 201, response.text
        external_ids.append(response.json()["id"])

    teacher = TestClient(admin.app)
    with teacher:
        login(teacher, owner_email, "Teacher-Search-2026!Aa")
        searched_teachers = teacher.get(
            "/api/v1/topics/advisor-options",
            params={"group": "teacher", "search": "Alice Advisor", "limit": 10},
        )
        assert searched_teachers.status_code == 200, searched_teachers.text
        teacher_body = searched_teachers.json()
        assert teacher_body["total"] == 1
        assert teacher_body["items"][0]["display_name"] == "Alice Advisor"
        assert teacher_body["items"][0]["email"] == "advisor.search.alice@example.com"
        assert teacher_body["limit"] == 10
        assert teacher_body["offset"] == 0

        self_search = teacher.get(
            "/api/v1/topics/advisor-options",
            params={"group": "teacher", "search": "Owner Teacher"},
        )
        assert self_search.status_code == 200, self_search.text
        assert self_search.json()["total"] == 0

        paged = teacher.get(
            "/api/v1/topics/advisor-options",
            params={"group": "external", "limit": 1, "offset": 0},
        )
        assert paged.status_code == 200, paged.text
        page_body = paged.json()
        assert page_body["total"] == 2
        assert len(page_body["items"]) == 1
        assert page_body["limit"] == 1
        assert page_body["offset"] == 0
        assert page_body["items"][0]["organisation"] == "Contoso Research"

        second_page = teacher.get(
            "/api/v1/topics/advisor-options",
            params={"group": "external", "limit": 1, "offset": 1},
        )
        assert second_page.status_code == 200, second_page.text
        second_body = second_page.json()
        assert second_body["offset"] == 1
        assert len(second_body["items"]) == 1
        assert second_body["items"][0]["organisation"] == "Northwind Labs"

        by_organisation = teacher.get(
            "/api/v1/topics/advisor-options",
            params={"group": "external", "search": "northwind"},
        )
        assert by_organisation.status_code == 200, by_organisation.text
        org_body = by_organisation.json()
        assert org_body["total"] == 1
        assert org_body["items"][0]["id"] == external_ids[0]
        assert org_body["items"][0]["display_name"] == "Clara External"

        missing_group = teacher.get("/api/v1/topics/advisor-options")
        assert missing_group.status_code == 422
