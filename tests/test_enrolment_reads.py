"""Read-surface tests for eligibility decisions, attempts, and term outcomes."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.modules.enrolment.models import (
    EligibilityDecision,
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.identity.roles import Role
from backend.modules.people.models import Student, Teacher
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask
from backend.modules.theses.models import Thesis
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    EligibilityResult,
    EligibilitySource,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisStatus,
    ThesisTermOutcomeStatus,
    ThesisTopicStatus,
)
from backend.shared.time import utc_now
from tests.support import create_account


def _login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text


def test_eligibility_attempt_and_term_outcome_reads(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree = admin.post(
        "/api/v1/degrees",
        headers=headers,
        json={
            "code": "P23-DEG",
            "name": "P2.3 degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    assert degree.status_code == 201, degree.text
    area = admin.post(
        "/api/v1/knowledge-areas",
        headers=headers,
        json={"code": "P23-AREA", "name": "P2.3 area"},
    )
    assert area.status_code == 201, area.text
    year = admin.post(
        "/api/v1/academic-years",
        headers=headers,
        json={
            "code": "P23-YEAR",
            "name": "P2.3 year",
            "starts_on": "2026-09-01",
            "ends_on": "2027-08-31",
        },
    )
    assert year.status_code == 201, year.text
    term = admin.post(
        "/api/v1/terms",
        headers=headers,
        json={
            "academic_year_id": year.json()["id"],
            "code": "P23-T1",
            "name": "P2.3 term",
            "sequence": 1,
            "starts_on": "2026-09-14",
            "ends_on": "2027-01-31",
            "inscription_deadline": "2026-11-30T23:59:00+00:00",
            "enrolment_opens_at": "2026-09-01T08:00:00+00:00",
            "enrolment_closes_at": "2026-09-30T23:59:00+00:00",
        },
    )
    assert term.status_code == 201, term.text
    call = admin.post(
        "/api/v1/defence-calls",
        headers=headers,
        json={
            "term_id": term.json()["id"],
            "code": "P23-CALL",
            "name": "P2.3 call",
            "kind": "ORDINARY",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-18",
        },
    )
    assert call.status_code == 201, call.text
    assert call.json()["enrolment_opens_at"] == "2026-09-01T08:00:00Z"
    assert call.json()["enrolment_closes_at"] == "2026-09-30T23:59:00Z"

    student_email = "attempt.student@example.com"
    student_password = "Attempt-Student-2026!Aa"
    create_account(
        database,
        email=student_email,
        password=student_password,
        roles=(Role.STUDENT,),
    )
    create_account(
        database,
        email="p23.teacher@example.com",
        password="P23-Teacher-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        student = session.query(Student).filter(Student.person.has(email=student_email)).one()
        teacher = (
            session.query(Teacher).filter(Teacher.person.has(email="p23.teacher@example.com")).one()
        )
        student.degree_id = degree.json()["id"]
        student.registrar_user_id = "P23-REG-1"
        topic = ThesisTopic(
            owner_teacher_id=teacher.id,
            title="P2.3 thesis",
            abstract="P2.3 thesis abstract.",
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
            status=ThesisStatus.INSCRIBED.value,
        )
        session.add(thesis)
        session.flush()
        task = RegistrarTask(
            task_type=RegistrarTaskType.ENROLMENT_IMPORT.value,
            status=RegistrarTaskStatus.COMPLETED.value,
            dedupe_key="p23-read-event",
        )
        session.add(task)
        session.flush()
        event = RegistrarEvent(
            task_id=task.id,
            student_id=student.id,
            event_type=RegistrarEventType.ENROLMENT_CONFIRMED.value,
            status=RegistrarEventStatus.APPLIED.value,
            external_reference="P23-ENR-1",
            dedupe_key="p23-read-enrolment",
            applied_at=utc_now(),
        )
        session.add(event)
        session.flush()
        decision = EligibilityDecision(
            thesis_id=thesis.id,
            student_id=student.id,
            result=EligibilityResult.ELIGIBLE.value,
            source=EligibilitySource.REGISTRAR_RESULT.value,
            external_reference="P23-ELIG-1",
            decided_at=utc_now(),
        )
        enrolment = TermEnrolment(
            student_id=student.id,
            thesis_id=thesis.id,
            term_id=term.json()["id"],
            status=TermEnrolmentStatus.ACTIVE.value,
        )
        session.add(enrolment)
        session.flush()
        attempt = ThesisAttempt(
            term_enrolment_id=enrolment.id,
            thesis_id=thesis.id,
            student_id=student.id,
            term_id=term.json()["id"],
            call_id=call.json()["id"],
            status=ThesisAttemptStatus.ENROLLED.value,
            enrolment_source=ThesisAttemptEnrolmentSource.ORDINARY.value,
            enrolment_confirmed_at=utc_now(),
            registrar_event_id=event.id,
        )
        session.add(decision)
        session.add(attempt)
        session.flush()
        outcome = ThesisTermOutcome(
            thesis_id=thesis.id,
            term_id=term.json()["id"],
            term_enrolment_id=enrolment.id,
            status=ThesisTermOutcomeStatus.PENDING.value,
            source_attempt_id=attempt.id,
        )
        session.add(outcome)
        session.flush()
        attempt_id = attempt.id
        thesis_id = thesis.id

    eligibility = admin.get("/api/v1/eligibility")
    assert eligibility.status_code == 200, eligibility.text
    body = eligibility.json()
    assert body["total"] == 1
    assert body["items"][0]["result"] == "ELIGIBLE"
    assert body["items"][0]["source"] == "REGISTRAR_RESULT"

    attempts = admin.get(f"/api/v1/theses/{thesis_id}/attempts")
    assert attempts.status_code == 200, attempts.text
    attempt_body = attempts.json()
    assert attempt_body["total"] == 1
    assert attempt_body["items"][0]["status"] == "ENROLLED"
    assert attempt_body["items"][0]["term_outcome"]["status"] == "PENDING"

    detail = admin.get(f"/api/v1/attempts/{attempt_id}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["id"] == attempt_id
    assert detail.json()["term_outcome"]["status"] == "PENDING"

    thesis_read = admin.get(f"/api/v1/theses/{thesis_id}")
    assert thesis_read.status_code == 200, thesis_read.text
    history = thesis_read.json()["attempts"]
    assert len(history) == 1, history
    assert history[0]["call_kind"] == "ORDINARY"
    assert history[0]["call_code"] == "P23-CALL"
    assert history[0]["call_name"] == "P2.3 call"
    assert history[0]["status"] == "ENROLLED"
    assert history[0]["appointments"] == []

    other_email = "other.student@example.com"
    other_password = "Other-Student-2026!Aa"
    create_account(
        database,
        email=other_email,
        password=other_password,
        roles=(Role.STUDENT,),
    )
    other = TestClient(admin.app)
    try:
        _login(other, other_email, other_password)
        assert other.get(f"/api/v1/attempts/{attempt_id}").status_code == 403
        assert other.get("/api/v1/eligibility").status_code == 403
    finally:
        other.close()
