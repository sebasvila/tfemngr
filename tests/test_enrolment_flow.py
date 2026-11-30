"""Enrolment application, attempt lifecycle, and term-outcome tests."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.enrolment.models import (
    EligibilityDecision,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.identity.roles import Role
from backend.modules.notifications.models import OutboxEvent
from backend.modules.people.models import Student, Teacher
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask
from backend.modules.theses.models import Thesis, ThesisDegree, ThesisSupervisor
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    EligibilitySource,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTermOutcomeStatus,
    ThesisTopicStatus,
)
from backend.shared.time import utc_now
from tests.support import create_account


def _setup(
    admin: TestClient,
    headers: dict[str, str],
    database: Database,
) -> tuple[str, str, str]:
    degree = admin.post(
        "/api/v1/degrees",
        headers=headers,
        json={
            "code": "ENR-DEG",
            "name": "Enrolment degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    assert degree.status_code == 201, degree.text
    area = admin.post(
        "/api/v1/knowledge-areas",
        headers=headers,
        json={"code": "ENR-AREA", "name": "Enrolment area"},
    )
    assert area.status_code == 201, area.text
    year = admin.post(
        "/api/v1/academic-years",
        headers=headers,
        json={
            "code": "ENR-YEAR",
            "name": "Enrolment year",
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
            "code": "ENR-T1",
            "name": "Enrolment term",
            "sequence": 1,
            "starts_on": "2026-09-14",
            "ends_on": "2027-01-31",
            "inscription_deadline": "2026-11-30T23:59:00+00:00",
            "enrolment_opens_at": "2026-09-01T08:00:00+00:00",
            "enrolment_closes_at": "2026-09-30T23:59:00+00:00",
        },
    )
    assert term.status_code == 201, term.text
    ordinary = admin.post(
        "/api/v1/defence-calls",
        headers=headers,
        json={
            "term_id": term.json()["id"],
            "code": "ENR-ORD",
            "name": "Ordinary call",
            "kind": "ORDINARY",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-18",
        },
    )
    assert ordinary.status_code == 201, ordinary.text
    additional = admin.post(
        "/api/v1/defence-calls",
        headers=headers,
        json={
            "term_id": term.json()["id"],
            "code": "ENR-ADD",
            "name": "Additional call",
            "kind": "ADDITIONAL",
            "submission_deadline": "2027-01-10T23:59:00+00:00",
            "defence_starts_on": "2027-01-20",
            "defence_ends_on": "2027-01-31",
        },
    )
    assert additional.status_code == 201, additional.text

    create_account(
        database,
        email="enr.student@example.com",
        password="Enr-Student-2026!Aa",
        roles=(Role.STUDENT,),
    )
    create_account(
        database,
        email="enr.teacher@example.com",
        password="Enr-Teacher-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        student = (
            session.query(Student).filter(Student.person.has(email="enr.student@example.com")).one()
        )
        teacher = (
            session.query(Teacher).filter(Teacher.person.has(email="enr.teacher@example.com")).one()
        )
        student.degree_id = degree.json()["id"]
        student.registrar_user_id = "ENR-REG-1"
        topic = ThesisTopic(
            owner_teacher_id=teacher.id,
            title="Enrolment thesis",
            abstract="Enrolment thesis abstract.",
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
            registrar_reference="ENR-THESIS-1",
            status=ThesisStatus.INSCRIBED.value,
        )
        session.add(thesis)
        session.flush()
        session.add(
            ThesisDegree(
                thesis_id=thesis.id,
                degree_id=degree.json()["id"],
                kind=ThesisDegreeKind.PRIMARY.value,
                code="ENR-DEG",
                name="Enrolment degree",
                level="UNDERGRADUATE",
                tfe_credits=12,
            )
        )
        session.add(
            ThesisSupervisor(
                thesis_id=thesis.id,
                teacher_id=teacher.id,
                role="ADVISOR",
            )
        )
        task = RegistrarTask(
            task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
            status=RegistrarTaskStatus.COMPLETED.value,
            thesis_id=thesis.id,
            student_name=student.person.display_name,
            degree_codes="ENR-DEG",
            title=thesis.title,
            modality=thesis.modality,
            credits=thesis.credits,
            approver_name=teacher.person.display_name,
            dedupe_key="enrolment-setup-task",
        )
        session.add(task)
        session.flush()
        session.add(
            RegistrarEvent(
                task_id=task.id,
                thesis_id=thesis.id,
                student_id=student.id,
                event_type=RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
                status=RegistrarEventStatus.APPLIED.value,
                external_reference="ENR-INSC-1",
                academic_year_id=year.json()["id"],
                dedupe_key="enrolment-setup-inscription",
                applied_at=utc_now(),
            )
        )
        thesis_id = thesis.id
    return term.json()["id"], "ENR-ORD", thesis_id


def _record_standing_eligibility(database: Database, thesis_id: str) -> None:
    with database.write_session() as session:
        thesis = session.get(Thesis, thesis_id)
        assert thesis is not None
        session.add(
            EligibilityDecision(
                thesis_id=thesis.id,
                student_id=thesis.student_id,
                result="ELIGIBLE",
                source=EligibilitySource.REGISTRAR_RESULT.value,
                external_reference="ENR-ELIG-SETUP",
                decided_at=datetime(2026, 9, 10, tzinfo=UTC),
                student_visible=True,
            )
        )


def _csv(
    call_code: str,
    *,
    external_reference: str,
    source: str = "ORDINARY",
    late_reason: str = "",
    enrolled_on: str = "2026-09-15",
) -> bytes:
    header = (
        "template_version,external_reference,academic_year_code,term_code,call_code,"
        "student_registrar_user_id,thesis_registrar_reference,enrolment_source,"
        "enrolled_on,late_reason,supersedes_external_reference,notes\n"
    )
    row = (
        f"enrolment-v1,{external_reference},ENR-YEAR,ENR-T1,{call_code},ENR-REG-1,"
        f"ENR-THESIS-1,{source},{enrolled_on},{late_reason},,\n"
    )
    return (header + row).encode()


def _upload_apply(
    admin: TestClient,
    headers: dict[str, str],
    content: bytes,
    name: str,
) -> dict:
    uploaded = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={"file": (name, content, "text/csv")},
    )
    assert uploaded.status_code == 201, uploaded.text
    applied = admin.post(
        f"/api/v1/registrar/imports/{uploaded.json()['id']}/apply",
        headers=headers,
    )
    assert applied.status_code == 200, applied.text
    return applied.json()


def test_ordinary_enrolment_cancel_and_privileged_reactivation(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    term_id, ordinary_code, thesis_id = _setup(admin, headers, database)
    call_id = next(
        call["id"]
        for call in admin.get(f"/api/v1/terms/{term_id}/calls").json()["items"]
        if call["code"] == ordinary_code
    )

    _record_standing_eligibility(database, thesis_id)
    applied = _upload_apply(
        admin,
        headers,
        _csv(ordinary_code, external_reference="ENR-1"),
        "enrolment-1.csv",
    )
    assert applied["status"] == "APPLIED"
    assert applied["applied_count"] == 1
    assert applied["task_id"] is None

    with database.read_session() as session:
        attempt = session.scalar(select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis_id))
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.ENROLLED.value
        assert attempt.enrolment_source == "ORDINARY"
        assert attempt.registrar_event_id is not None
        outcome = session.scalar(
            select(ThesisTermOutcome).where(ThesisTermOutcome.thesis_id == thesis_id)
        )
        assert outcome is not None
        assert outcome.status == ThesisTermOutcomeStatus.PENDING.value
        attempt_id = attempt.id
        version = attempt.version
        decision = session.scalar(
            select(EligibilityDecision).where(EligibilityDecision.thesis_id == thesis_id)
        )
        assert decision is not None
        assert decision.source == EligibilitySource.REGISTRAR_RESULT.value
        assert decision.student_visible is True
        assert session.scalar(select(OutboxEvent)) is None

    detail = admin.get(f"/api/v1/attempts/{attempt_id}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["term_outcome"]["status"] == "PENDING"

    cancelled = admin.post(
        f"/api/v1/attempts/{attempt_id}/cancel",
        headers=headers,
        json={"reason": "Enrolment recorded in error.", "version": version},
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "CANCELLED"
    assert cancelled.json()["cancellation_reason"] == "Enrolment recorded in error."
    cancelled_version = cancelled.json()["version"]

    before = admin.get(f"/api/v1/attempts/{attempt_id}").json()
    assert before["status"] == "CANCELLED"

    reactivated = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations",
        headers=headers,
        json={
            "term_id": term_id,
            "call_id": call_id,
            "enrolment_source": "ORDINARY",
            "enrolled_on": "2026-09-16",
            "external_reference": "ENR-2",
            "correction_reason": "The cancellation was recorded in error.",
            "expected_attempt_id": attempt_id,
        },
    )
    assert reactivated.status_code == 200, reactivated.text
    assert reactivated.json()["status"] == "ENROLLED"
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.ENROLLED.value
        assert attempt.cancellation_reason is None
        events = list(
            session.scalars(
                select(RegistrarEvent)
                .where(
                    RegistrarEvent.thesis_id == thesis_id,
                    RegistrarEvent.event_type.in_(
                        {
                            RegistrarEventType.ENROLMENT_CONFIRMED.value,
                            RegistrarEventType.ENROLMENT_REACTIVATED.value,
                        }
                    ),
                )
                .order_by(RegistrarEvent.created_at, RegistrarEvent.id)
            ).all()
        )
        assert [event.event_type for event in events] == [
            RegistrarEventType.ENROLMENT_CONFIRMED.value,
            RegistrarEventType.ENROLMENT_REACTIVATED.value,
        ]
        cancellation = session.scalar(
            select(RegistrarEvent).where(
                RegistrarEvent.thesis_id == thesis_id,
                RegistrarEvent.event_type == RegistrarEventType.ENROLMENT_CANCELLED.value,
            )
        )
        assert cancellation is not None
        reactivation = session.scalar(
            select(RegistrarEvent).where(
                RegistrarEvent.thesis_id == thesis_id,
                RegistrarEvent.event_type == RegistrarEventType.ENROLMENT_REACTIVATED.value,
            )
        )
        assert reactivation is not None
        assert reactivation.task_id is None
        assert cancelled_version >= 2


def test_late_ordinary_enrolment_notifies_student(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    _, ordinary_code, thesis_id = _setup(admin, headers, database)
    _record_standing_eligibility(database, thesis_id)

    applied = _upload_apply(
        admin,
        headers,
        _csv(
            ordinary_code,
            external_reference="ENR-LATE",
            source="LATE_ORDINARY",
            late_reason="Late confirmation received before the deadline.",
            enrolled_on="2026-11-10",
        ),
        "late-enrolment.csv",
    )
    assert applied["status"] == "APPLIED"
    with database.read_session() as session:
        attempt = session.scalar(select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis_id))
        assert attempt is not None
        assert attempt.enrolment_source == "LATE_ORDINARY"
        assert attempt.late_reason == "Late confirmation received before the deadline."
        decision = session.scalar(
            select(EligibilityDecision).where(EligibilityDecision.thesis_id == thesis_id)
        )
        assert decision is not None
        assert decision.source == EligibilitySource.REGISTRAR_RESULT.value
        outbox = list(session.scalars(select(OutboxEvent)).all())
        assert len(outbox) == 1
        payload = json.loads(outbox[0].payload_json)
        assert payload["template_key"] == "late-enrolment-accepted"


def test_additional_attempt_after_ordinary_attempt_is_terminal(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    _, ordinary_code, thesis_id = _setup(admin, headers, database)
    _record_standing_eligibility(database, thesis_id)

    _upload_apply(
        admin,
        headers,
        _csv(ordinary_code, external_reference="ENR-ORD-1"),
        "ordinary.csv",
    )
    rejected = _upload_apply(
        admin,
        headers,
        _csv("ENR-ADD", external_reference="ENR-ADD-0", source="ADDITIONAL"),
        "additional-too-early.csv",
    )
    assert rejected["applied_count"] == 0
    assert rejected["rows"][0]["error_code"] == "ROW_MISMATCH"
    with database.read_session() as session:
        ordinary = session.scalar(select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis_id))
        assert ordinary is not None
        ordinary_id = ordinary.id
        ordinary_version = ordinary.version
    cancelled = admin.post(
        f"/api/v1/attempts/{ordinary_id}/cancel",
        headers=headers,
        json={"reason": "Moving to the additional call.", "version": ordinary_version},
    )
    assert cancelled.status_code == 200, cancelled.text

    applied = _upload_apply(
        admin,
        headers,
        _csv("ENR-ADD", external_reference="ENR-ADD-1", source="ADDITIONAL"),
        "additional.csv",
    )
    assert applied["status"] == "APPLIED"
    with database.read_session() as session:
        attempts = list(
            session.scalars(
                select(ThesisAttempt)
                .where(ThesisAttempt.thesis_id == thesis_id)
                .order_by(ThesisAttempt.created_at)
            ).all()
        )
        assert len(attempts) == 2
        assert attempts[0].status == ThesisAttemptStatus.CANCELLED.value
        assert attempts[1].status == ThesisAttemptStatus.ENROLLED.value
        assert attempts[1].enrolment_source == "ADDITIONAL"
        assert attempts[1].additional_call_eligible_at is None


def test_bulk_enrolment_rejects_cancelled_reactivation(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    _term_id, ordinary_code, thesis_id = _setup(admin, headers, database)
    _record_standing_eligibility(database, thesis_id)
    applied = _upload_apply(
        admin,
        headers,
        _csv(ordinary_code, external_reference="ENR-BULK-1"),
        "enrolment-bulk-1.csv",
    )
    assert applied["status"] == "APPLIED"
    with database.read_session() as session:
        attempt = session.scalar(select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis_id))
        assert attempt is not None
        attempt_id = attempt.id
        version = attempt.version

    cancelled = admin.post(
        f"/api/v1/attempts/{attempt_id}/cancel",
        headers=headers,
        json={"reason": "Recorded in error.", "version": version},
    )
    assert cancelled.status_code == 200, cancelled.text

    uploaded = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={
            "file": (
                "enrolment-bulk-2.csv",
                _csv(ordinary_code, external_reference="ENR-BULK-2"),
                "text/csv",
            )
        },
    )
    assert uploaded.status_code == 201, uploaded.text
    rows = uploaded.json()["rows"]
    assert rows[0]["status"] == "INVALID"
    assert rows[0]["error_code"] == "ROW_CORRECTION_REQUIRES_SINGULAR"


def test_missing_eligibility_blocks_normal_enrolment_and_privileged_grant_succeeds(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    term_id, ordinary_code, thesis_id = _setup(admin, headers, database)
    call_id = next(
        call["id"]
        for call in admin.get(f"/api/v1/terms/{term_id}/calls").json()["items"]
        if call["code"] == ordinary_code
    )
    body = {
        "term_id": term_id,
        "call_id": call_id,
        "enrolment_source": "ORDINARY",
        "enrolled_on": "2026-09-15",
        "external_reference": "ENR-NO-ELIG",
    }
    rejected = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations",
        headers=headers,
        json=body,
    )
    assert rejected.status_code == 409, rejected.text

    granted = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations",
        headers=headers,
        json={
            **body,
            "external_reference": "ENR-GRANTED",
            "grant_eligibility": True,
            "correction_reason": "The Registrar's Office confirmed the enrolment and eligibility.",
        },
    )
    assert granted.status_code == 200, granted.text
    with database.read_session() as session:
        decision = session.scalar(
            select(EligibilityDecision).where(EligibilityDecision.thesis_id == thesis_id)
        )
        assert decision is not None
        assert decision.result == "ELIGIBLE"
        assert decision.source == EligibilitySource.REGISTRAR_ENROLMENT_RECONCILIATION.value
        assert decision.student_visible is True
        assert session.scalar(select(OutboxEvent)) is None


def test_candidate_exports_are_prefilled_and_optional(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    term_id, ordinary_code, thesis_id = _setup(admin, headers, database)
    calls = admin.get(f"/api/v1/terms/{term_id}/calls").json()["items"]
    call_id = next(call["id"] for call in calls if call["code"] == ordinary_code)

    eligibility_export = admin.get(f"/api/v1/registrar/terms/{term_id}/eligibility-candidates.csv")
    assert eligibility_export.status_code == 200, eligibility_export.text
    eligibility_lines = eligibility_export.text.strip().splitlines()
    assert eligibility_lines[0].startswith("template_version,external_reference")
    assert len(eligibility_lines) == 2
    assert "ENR-REG-1" in eligibility_lines[1]
    assert "ENR-THESIS-1" in eligibility_lines[1]

    eligibility = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/eligibility",
        headers=headers,
        json={
            "term_id": term_id,
            "result": "ELIGIBLE",
            "external_reference": "ENR-ELIG-1",
            "decided_on": "2026-09-10",
        },
    )
    assert eligibility.status_code == 200, eligibility.text

    after_eligibility = admin.get(f"/api/v1/registrar/terms/{term_id}/eligibility-candidates.csv")
    assert after_eligibility.status_code == 200, after_eligibility.text
    assert len(after_eligibility.text.strip().splitlines()) == 1

    enrolment_export = admin.get(
        f"/api/v1/registrar/terms/{term_id}/enrolment-candidates.csv",
        params={"call_id": call_id},
    )
    assert enrolment_export.status_code == 200, enrolment_export.text
    enrolment_lines = enrolment_export.text.strip().splitlines()
    assert enrolment_lines[0].startswith("template_version,external_reference")
    assert len(enrolment_lines) == 2
    assert "ENR-REG-1" in enrolment_lines[1]
    assert "ORDINARY" in enrolment_lines[1]


def test_singular_enrolment_initial_and_idempotent(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    term_id, ordinary_code, thesis_id = _setup(admin, headers, database)
    call_id = next(
        call["id"]
        for call in admin.get(f"/api/v1/terms/{term_id}/calls").json()["items"]
        if call["code"] == ordinary_code
    )
    _record_standing_eligibility(database, thesis_id)
    body = {
        "term_id": term_id,
        "call_id": call_id,
        "enrolment_source": "ORDINARY",
        "enrolled_on": "2026-09-15",
        "external_reference": "ENR-SINGULAR-1",
    }
    first = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations",
        headers=headers,
        json=body,
    )
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "ENROLLED"
    again = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations",
        headers=headers,
        json=body,
    )
    assert again.status_code == 200, again.text
    assert again.json()["id"] == first.json()["id"]
    duplicate = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations",
        headers=headers,
        json={**body, "external_reference": "ENR-SINGULAR-2"},
    )
    assert duplicate.status_code == 409, duplicate.text
