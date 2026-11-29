"""Candidate eligibility runs and official eligibility imports."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.enrolment.models import EligibilityDecision
from backend.modules.identity.roles import Role
from backend.modules.notifications.models import OutboxEvent
from backend.modules.people.models import Student, Teacher
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    EligibilityResult,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTopicStatus,
)
from backend.shared.time import utc_now
from tests.support import create_account


def _csv(
    *,
    external_reference: str,
    result: str,
    supersedes: str = "",
    reason_code: str = "",
    reason_text: str = "",
) -> bytes:
    header = (
        "template_version,external_reference,academic_year_code,term_code,"
        "student_registrar_user_id,thesis_registrar_reference,result,reason_code,"
        "reason_text,decided_on,supersedes_external_reference,notes\n"
    )
    row = (
        f"eligibility-v1,{external_reference},ELIG-YEAR,ELIG-T1,ELIG-REG-1,"
        f"ELIG-THESIS-1,{result},{reason_code},{reason_text},2026-11-19,{supersedes},\n"
    )
    return (header + row).encode()


def _setup(
    admin: TestClient,
    headers: dict[str, str],
    database: Database,
) -> tuple[str, str]:
    degree = admin.post(
        "/api/v1/degrees",
        headers=headers,
        json={
            "code": "ELIG-DEG",
            "name": "Eligibility degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    assert degree.status_code == 201, degree.text
    area = admin.post(
        "/api/v1/knowledge-areas",
        headers=headers,
        json={"code": "ELIG-AREA", "name": "Eligibility area"},
    )
    assert area.status_code == 201, area.text
    year = admin.post(
        "/api/v1/academic-years",
        headers=headers,
        json={
            "code": "ELIG-YEAR",
            "name": "Eligibility year",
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
            "code": "ELIG-T1",
            "name": "Eligibility term",
            "sequence": 1,
            "starts_on": "2026-09-14",
            "ends_on": "2027-01-31",
            "inscription_deadline": "2026-11-30T23:59:00+00:00",
            "enrolment_opens_at": "2026-09-01T08:00:00+00:00",
            "enrolment_closes_at": "2026-09-30T23:59:00+00:00",
        },
    )
    assert term.status_code == 201, term.text
    create_account(
        database,
        email="elig.student@example.com",
        password="Elig-Student-2026!Aa",
        roles=(Role.STUDENT,),
    )
    create_account(
        database,
        email="elig.teacher@example.com",
        password="Elig-Teacher-2026!Aa",
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        student = (
            session.query(Student)
            .filter(Student.person.has(email="elig.student@example.com"))
            .one()
        )
        teacher = (
            session.query(Teacher)
            .filter(Teacher.person.has(email="elig.teacher@example.com"))
            .one()
        )
        student.degree_id = degree.json()["id"]
        student.registrar_user_id = "ELIG-REG-1"
        topic = ThesisTopic(
            owner_teacher_id=teacher.id,
            title="Eligibility thesis",
            abstract="Eligibility thesis abstract.",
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
            registrar_reference="ELIG-THESIS-1",
            status=ThesisStatus.INSCRIBED.value,
        )
        session.add(thesis)
        session.flush()
        session.add(
            ThesisDegree(
                thesis_id=thesis.id,
                degree_id=degree.json()["id"],
                kind=ThesisDegreeKind.PRIMARY.value,
                code="ELIG-DEG",
                name="Eligibility degree",
                level="UNDERGRADUATE",
                tfe_credits=12,
            )
        )
        task = RegistrarTask(
            task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
            status=RegistrarTaskStatus.COMPLETED.value,
            thesis_id=thesis.id,
            student_name=student.person.display_name,
            degree_codes="ELIG-DEG",
            title=thesis.title,
            modality=thesis.modality,
            credits=thesis.credits,
            approver_name=teacher.person.display_name,
            dedupe_key="eligibility-setup-task",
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
                external_reference="ELIG-INSC-1",
                academic_year_id=year.json()["id"],
                dedupe_key="eligibility-setup-inscription",
                applied_at=utc_now(),
            )
        )
    return term.json()["id"], thesis.id


def _upload_and_apply(
    admin: TestClient,
    headers: dict[str, str],
    *,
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


def test_candidate_run_and_official_eligibility_correction(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    term_id, thesis_id = _setup(admin, headers, database)

    run = admin.post(
        f"/api/v1/terms/{term_id}/eligibility-runs",
        headers=headers,
    )
    assert run.status_code == 200, run.text
    assert run.json()["candidate_count"] == 1
    candidate = run.json()["candidates"][0]
    assert candidate["thesis_id"] == thesis_id
    assert candidate["student_registrar_user_id"] == "ELIG-REG-1"
    assert candidate["degree_codes"] == ["ELIG-DEG"]

    first = _upload_and_apply(
        admin,
        headers,
        content=_csv(external_reference="ELIG-1", result="ELIGIBLE"),
        name="eligibility-1.csv",
    )
    assert first["status"] == "APPLIED"
    assert first["applied_count"] == 1
    assert first["task_id"] is None
    with database.read_session() as session:
        first_decision = session.scalar(
            select(EligibilityDecision).where(EligibilityDecision.external_reference == "ELIG-1")
        )
        assert first_decision is not None
        assert first_decision.result == EligibilityResult.ELIGIBLE.value
        assert first_decision.event_id is not None
        assert first_decision.notified_at is not None
        first_decision_id = first_decision.id
        outbox = list(session.scalars(select(OutboxEvent)).all())
        assert len(outbox) == 1
        payload = json.loads(outbox[0].payload_json)
        assert payload["template_key"] == "eligibility-confirmed"

    correction = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/eligibility",
        headers=headers,
        json={
            "term_id": term_id,
            "result": "NOT_ELIGIBLE",
            "reason_code": "NOT_ENROLLED",
            "reason_text": "The student is not enrolled in the term.",
            "external_reference": "ELIG-2",
            "decided_on": "2026-11-20",
            "supersedes_decision_id": first_decision_id,
            "correction_reason": "The Registrar's Office corrected the result.",
        },
    )
    assert correction.status_code == 200, correction.text
    assert correction.json()["result"] == "NOT_ELIGIBLE"
    duplicate_initial = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/eligibility",
        headers=headers,
        json={
            "term_id": term_id,
            "result": "ELIGIBLE",
            "external_reference": "ELIG-3",
            "decided_on": "2026-11-21",
        },
    )
    assert duplicate_initial.status_code == 409, duplicate_initial.text
    with database.read_session() as session:
        decisions = list(
            session.scalars(
                select(EligibilityDecision).order_by(EligibilityDecision.created_at)
            ).all()
        )
        assert len(decisions) == 2
        assert decisions[0].superseded_by_id == decisions[1].id
        assert decisions[0].correction_reason == "The Registrar's Office corrected the result."
        assert decisions[1].result == EligibilityResult.NOT_ELIGIBLE.value
        assert decisions[1].notified_at is not None
        correction_event = session.scalar(
            select(RegistrarEvent).where(RegistrarEvent.external_reference == "ELIG-2")
        )
        assert correction_event is not None
        assert correction_event.task_id is None
        assert correction_event.event_type == RegistrarEventType.ELIGIBILITY_CORRECTED.value
        outbox = list(session.scalars(select(OutboxEvent)).all())
        assert len(outbox) == 2
        payload = json.loads(outbox[1].payload_json)
        assert payload["template_key"] == "eligibility-corrected"

    after = admin.post(
        f"/api/v1/terms/{term_id}/eligibility-runs",
        headers=headers,
    )
    assert after.status_code == 200, after.text
    assert after.json()["candidate_count"] == 0


def test_bulk_eligibility_rejects_supersede(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    term_id, _thesis_id = _setup(admin, headers, database)

    first = _upload_and_apply(
        admin,
        headers,
        content=_csv(external_reference="ELIG-BULK-1", result="ELIGIBLE"),
        name="eligibility-bulk-1.csv",
    )
    assert first["status"] == "APPLIED"

    uploaded = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={
            "file": (
                "eligibility-bulk-2.csv",
                _csv(
                    external_reference="ELIG-BULK-2",
                    result="NOT_ELIGIBLE",
                    reason_code="NOT_ENROLLED",
                    supersedes="ELIG-BULK-1",
                ),
                "text/csv",
            )
        },
    )
    assert uploaded.status_code == 201, uploaded.text
    rows = uploaded.json()["rows"]
    assert rows[0]["status"] == "INVALID"
    assert rows[0]["error_code"] == "ROW_CORRECTION_REQUIRES_SINGULAR"
