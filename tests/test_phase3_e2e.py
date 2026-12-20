"""P3.6 Phase 3 end-to-end paths for single-degree and DDST/additional flows."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from fastapi import FastAPI
from sqlalchemy import select

from backend.cli.fixtures.files import synthetic_auxiliary_zip, synthetic_pdf
from backend.config import Settings
from backend.modules.admin.models import FoundationSetting
from backend.modules.committees.models import Committee, CommitteeMember
from backend.modules.dossier.hooks import AttemptLifecycleNotifications
from backend.modules.dossier.models import SubmissionAccessGrant
from backend.modules.enrolment.deadlines import DEADLINE_CUTOVER_KEY, EnrollmentDeadlineWorker
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.people.models import Teacher, TeacherArea, TeacherDegree
from backend.modules.reference.models import (
    DefenceCall,
    Degree,
    DoubleDegreeBase,
    KnowledgeArea,
)
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.platform.db import Database
from backend.shared.domain import DegreeKind, DegreeLevel, RecordStatus
from tests.p31_support import PASSWORD, P31World, create_world
from tests.p32_support import csrf, logged_in_client, upload_version
from tests.p33_support import (
    active_scheme,
    approval_payload,
    attempt_version,
    full_scores,
    make_clerk_admin,
    scheme_dimensions_for,
)
from tests.p34_support import add_appointment
from tests.support import create_account


def _prepare_committee_teachers(
    database: Database,
    world: P31World,
    *,
    prefix: str,
    degree_id: str,
) -> list[dict[str, str]]:
    from backend.modules.identity.roles import Role

    with database.write_session() as session:
        degree = session.get(Degree, degree_id)
        assert degree is not None
        other_area = KnowledgeArea(
            code=f"{prefix}-OTHER-AREA",
            name=f"{prefix} other area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add(other_area)
        session.flush()
        other_area_id = other_area.id
        thesis = session.get(Thesis, world.thesis_ids[0])
        assert thesis is not None
        session.add(
            ThesisSupervisor(
                thesis_id=thesis.id,
                teacher_id=world.teacher_id,
                role="ADVISOR",
            )
        )
    specs = (
        ("president", world.area_id),
        ("vocal", world.area_id),
        ("second", other_area_id),
    )
    result: list[dict[str, str]] = []
    for index, (suffix, area_id) in enumerate(specs):
        email = f"{prefix.lower()}.member{index}@example.com"
        create_account(database, email=email, password=PASSWORD, roles=(Role.TEACHER,))
        with database.write_session() as session:
            teacher = session.scalar(select(Teacher).where(Teacher.person.has(email=email)))
            assert teacher is not None
            teacher.full_time = True
            session.add(TeacherArea(teacher_id=teacher.id, area_id=area_id))
            if suffix != "second":
                session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree_id))
            session.flush()
            result.append(
                {
                    "email": email,
                    "teacher_id": teacher.id,
                    "area_id": area_id,
                }
            )
    return result


def _run_committee(
    admin,
    headers: dict[str, str],
    *,
    call_id: str,
    attempt_id: str | None = None,
    trigger: str = "MAIN",
    scope: str = "CALL",
) -> dict:
    payload: dict[str, object] = {"scope": scope, "trigger": trigger}
    if attempt_id is not None:
        payload["attempt_id"] = attempt_id
    response = admin.post(
        f"/api/v1/defence-calls/{call_id}/committee-runs",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def _set_cutover(database: Database, value: datetime) -> None:
    with database.write_session() as session:
        setting = session.scalar(
            select(FoundationSetting).where(FoundationSetting.key == DEADLINE_CUTOVER_KEY)
        )
        if setting is None:
            session.add(
                FoundationSetting(
                    key=DEADLINE_CUTOVER_KEY,
                    value=value.isoformat(),
                    description="P3.6 E2E deadline cutover",
                )
            )
        else:
            setting.value = value.isoformat()


def test_single_degree_phase3_e2e_from_enrolment_to_dossier_and_access_log(
    app: FastAPI,
    database: Database,
    superuser_client,
) -> None:
    admin, admin_headers, _ = superuser_client
    world = create_world(database, prefix="P36E1", students=1)
    members = _prepare_committee_teachers(
        database,
        world,
        prefix="P36E1",
        degree_id=world.degree_id,
    )

    confirmed = admin.post(
        f"/api/v1/registrar/theses/{world.thesis_ids[0]}/enrolment-confirmations",
        headers=admin_headers,
        json={
            "term_id": world.term1_id,
            "call_id": world.ordinary_call_id,
            "enrolment_source": "ORDINARY",
            "enrolled_on": date.today().isoformat(),
            "external_reference": "P36E1-ORD-EN",
        },
    )
    assert confirmed.status_code == 200, confirmed.text
    attempt_id = confirmed.json()["id"]
    assert confirmed.json()["status"] == "ENROLLED"
    committee_run = _run_committee(
        admin,
        admin_headers,
        call_id=world.ordinary_call_id,
    )
    assert committee_run["status"] == "COMPLETED", committee_run
    committee_id = next(
        item["id"] for item in committee_run["committees"] if item["attempt_id"] == attempt_id
    )
    appointment_id, _slot_id, _room_id = add_appointment(
        database,
        attempt_id=attempt_id,
        committee_id=committee_id,
        call_id=world.ordinary_call_id,
        state="CONFIRMED",
        room_code="P36E1-ROOM",
        room_name="P36E1 room",
    )

    v1_pdf = synthetic_pdf("P36E1-V1")
    v2_pdf = synthetic_pdf("P36E1-V2")
    v2_aux = synthetic_auxiliary_zip("P36E1-V2-AUX")
    with logged_in_client(app, world.student_emails[0], PASSWORD) as student:
        first = upload_version(
            student,
            attempt_id,
            manuscript=(v1_pdf.filename, v1_pdf.content, v1_pdf.media_type),
            idempotency_key="p36-e1-v1",
        )
        assert first.status_code == 201, first.text
        first_version = first.json()["version"]
        submission_id = first_version["submission_id"]

        replacement = upload_version(
            student,
            attempt_id,
            manuscript=(v2_pdf.filename, v2_pdf.content, v2_pdf.media_type),
            auxiliary=(v2_aux.filename, v2_aux.content, v2_aux.media_type),
            expected_active_version_id=first_version["id"],
            idempotency_key="p36-e1-v2",
        )
        assert replacement.status_code == 201, replacement.text
        active_version = replacement.json()["version"]
        assert active_version["version_number"] == 2

        history = student.get(f"/api/v1/submissions/{submission_id}/versions")
        assert history.status_code == 200, history.text
        items = history.json()["items"]
        assert [item["version_number"] for item in items] == [2, 1]
        assert [item["status"] for item in items] == ["ACTIVE", "SUPERSEDED"]
        assert {row["file_kind"] for row in active_version["files"]} == {
            "MANUSCRIPT",
            "AUXILIARY",
        }
        student_submission = student.get(f"/api/v1/attempts/{attempt_id}/submission")
        assert student_submission.status_code == 200, student_submission.text
        assert student_submission.json()["status"] == "OPEN"
        superseded_download = student.get(
            f"/api/v1/submission-versions/{first_version['id']}/files/MANUSCRIPT"
        )
        assert superseded_download.status_code == 200, superseded_download.text
        assert superseded_download.content == v1_pdf.content

    with logged_in_client(app, "p36e1.teacher@example.com", PASSWORD) as teacher:
        queue = teacher.get("/api/v1/approver/submissions")
        assert queue.status_code == 200, queue.text
        assert [item["attempt_id"] for item in queue.json()["items"]] == [attempt_id]
        review = teacher.get(f"/api/v1/submission-versions/{active_version['id']}/review")
        assert review.status_code == 200, review.text
        assert review.json()["can_edit"] is True
        assert review.json()["can_approve"] is False

        plagiarism = teacher.post(
            f"/api/v1/submission-versions/{active_version['id']}/checks",
            headers=csrf(teacher),
            json={"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
        )
        assert plagiarism.status_code == 200, plagiarism.text
        text_format = teacher.post(
            f"/api/v1/submission-versions/{active_version['id']}/checks",
            headers=csrf(teacher),
            json={"check_type": "FORMAT", "outcome": "PASSED"},
        )
        assert text_format.status_code == 200, text_format.text

        scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
        dimensions = scheme_dimensions_for(database, scheme.id)
        draft = teacher.put(
            f"/api/v1/submission-versions/{active_version['id']}/evaluation",
            headers=csrf(teacher),
            json={"scores": full_scores(dimensions, score="7.50")},
        )
        assert draft.status_code == 200, draft.text
        assert draft.json()["status"] == "DRAFT"
        submitted = teacher.post(
            f"/api/v1/submission-versions/{active_version['id']}/evaluation/submit",
            headers=csrf(teacher),
            json={"expected_version": draft.json()["version"]},
        )
        assert submitted.status_code == 200, submitted.text
        assert submitted.json()["status"] == "COMPLETED"
        notice = teacher.put(
            f"/api/v1/submission-versions/{active_version['id']}/private-notice",
            headers=csrf(teacher),
            json={"content": "P36E1 private committee notice"},
        )
        assert notice.status_code == 200, notice.text
        ready = teacher.get(f"/api/v1/submission-versions/{active_version['id']}/review")
        assert ready.status_code == 200, ready.text
        assert ready.json()["can_approve"] is True
        approved = teacher.post(
            f"/api/v1/submission-versions/{active_version['id']}/approve",
            headers=csrf(teacher),
            json=approval_payload(attempt_version(database, attempt_id)),
        )
        assert approved.status_code == 200, approved.text
        approval = approved.json()
        assert approval["attempt_status"] == "APPROVED_FOR_DEFENCE"
        assert approval["submission_status"] == "LOCKED"
        assert approval["version"]["approved_at"] is not None
        assert approval["evaluation"]["status"] == "FROZEN"
        assert approval["private_notice"]["frozen_at"] is not None

    with logged_in_client(app, world.student_emails[0], PASSWORD) as student:
        locked = upload_version(
            student,
            attempt_id,
            manuscript=(v1_pdf.filename, v1_pdf.content, v1_pdf.media_type),
            expected_active_version_id=active_version["id"],
            idempotency_key="p36-e1-locked",
        )
        assert locked.status_code == 409, locked.text
        assert locked.json()["code"] == "SUBMISSION_LOCKED"

    member = next(item for item in members if item["email"].endswith("member0@example.com"))
    with logged_in_client(app, member["email"], PASSWORD) as committee_member:
        dossier = committee_member.get(f"/api/v1/attempts/{attempt_id}/dossier")
        assert dossier.status_code == 200, dossier.text
        body = dossier.json()
        assert body["attempt_id"] == attempt_id
        assert body["submission_id"] == submission_id
        assert body["version"]["id"] == active_version["id"]
        assert body["private_notice"]["content"] == "P36E1 private committee notice"
        assert body["appointment"]["id"] == appointment_id
        assert body["appointment"]["state"] == "CONFIRMED"
        assert {item["file_kind"] for item in body["version"]["files"]} == {
            "MANUSCRIPT",
            "AUXILIARY",
        }
        assert "checks" not in body and "evaluation" not in body
        manuscript_download = committee_member.get(
            f"/api/v1/attempts/{attempt_id}/dossier/files/MANUSCRIPT"
        )
        assert manuscript_download.status_code == 200, manuscript_download.text
        assert manuscript_download.content == v2_pdf.content
        auxiliary_download = committee_member.get(
            f"/api/v1/attempts/{attempt_id}/dossier/files/AUXILIARY"
        )
        assert auxiliary_download.status_code == 200, auxiliary_download.text
        assert auxiliary_download.content == v2_aux.content

    access_log = admin.get(
        f"/api/v1/submission-versions/{active_version['id']}/access-log",
        params={"limit": 25, "offset": 0},
    )
    assert access_log.status_code == 200, access_log.text
    kinds = {item["access_kind"] for item in access_log.json()["items"]}
    assert {"REVIEW_VIEW", "DOSSIER_VIEW", "DOSSIER_FILE_DOWNLOAD"} <= kinds
    assert access_log.json()["total"] >= 4

    with database.read_session() as session:
        grants = list(
            session.scalars(
                select(SubmissionAccessGrant).where(SubmissionAccessGrant.attempt_id == attempt_id)
            ).all()
        )
        assert len(grants) == 3
        assert all(grant.revoked_at is None for grant in grants)


def test_ddst_phase3_e2e_expiry_additional_call_reuse_and_dossier(
    app: FastAPI,
    database: Database,
    app_settings: Settings,
    superuser_client,
) -> None:
    admin, admin_headers, _ = superuser_client
    world = create_world(database, prefix="P36E2", students=1)
    with database.write_session() as session:
        degree = session.get(Degree, world.degree_id)
        assert degree is not None
        base_a = Degree(
            code="P36E2-BA",
            name="P36E2 base A",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        base_b = Degree(
            code="P36E2-BB",
            name="P36E2 base B",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([base_a, base_b])
        session.flush()
        degree.kind = DegreeKind.DOUBLE.value
        session.add_all(
            [
                DoubleDegreeBase(
                    double_degree_id=degree.id,
                    base_degree_id=base_a.id,
                    position=1,
                ),
                DoubleDegreeBase(
                    double_degree_id=degree.id,
                    base_degree_id=base_b.id,
                    position=2,
                ),
            ]
        )
        session.flush()
    members = _prepare_committee_teachers(
        database,
        world,
        prefix="P36E2",
        degree_id=world.degree_id,
    )

    ordinary = admin.post(
        f"/api/v1/registrar/theses/{world.thesis_ids[0]}/enrolment-confirmations",
        headers=admin_headers,
        json={
            "term_id": world.term1_id,
            "call_id": world.ordinary_call_id,
            "enrolment_source": "ORDINARY",
            "enrolled_on": date.today().isoformat(),
            "external_reference": "P36E2-ORD-EN",
        },
    )
    assert ordinary.status_code == 200, ordinary.text
    ordinary_attempt_id = ordinary.json()["id"]
    ordinary_run = _run_committee(
        admin,
        admin_headers,
        call_id=world.ordinary_call_id,
    )
    assert ordinary_run["status"] == "COMPLETED", ordinary_run
    ordinary_committee_id = next(
        item["id"]
        for item in ordinary_run["committees"]
        if item["attempt_id"] == ordinary_attempt_id
    )
    appointment_id, _slot_id, _room_id = add_appointment(
        database,
        attempt_id=ordinary_attempt_id,
        committee_id=ordinary_committee_id,
        call_id=world.ordinary_call_id,
        state="CONFIRMED",
        room_code="P36E2-ROOM",
        room_name="P36E2 room",
    )

    ordinary_pdf = synthetic_pdf("P36E2-ORD")
    with logged_in_client(app, world.student_emails[0], PASSWORD) as student:
        upload = upload_version(
            student,
            ordinary_attempt_id,
            manuscript=(ordinary_pdf.filename, ordinary_pdf.content, ordinary_pdf.media_type),
            idempotency_key="p36-e2-ordinary",
        )
        assert upload.status_code == 201, upload.text
        ordinary_version_id = upload.json()["version"]["id"]
        before_calendar = student.get("/api/v1/me/term-calendar")
        assert before_calendar.status_code == 200, before_calendar.text
        assert [call["kind"] for call in before_calendar.json()["calls"]] == ["ORDINARY"]

    with database.read_session() as session:
        call = session.get(DefenceCall, world.ordinary_call_id)
        assert call is not None
        ordinary_deadline = call.submission_deadline.astimezone(UTC)
    _set_cutover(database, ordinary_deadline - timedelta(days=1))
    summary = EnrollmentDeadlineWorker(
        database,
        clock=lambda: ordinary_deadline + timedelta(seconds=1),
        notifications=AttemptLifecycleNotifications(
            timezone=app_settings.timezone,
            max_attempts=app_settings.outbox_max_attempts,
        ),
    ).process_once()
    assert ordinary_attempt_id in summary.expired_attempt_ids
    assert appointment_id in summary.cancelled_appointment_ids
    with database.read_session() as session:
        expired_attempt = session.get(ThesisAttempt, ordinary_attempt_id)
        assert expired_attempt is not None
        assert expired_attempt.status == "EXPIRED"
        assert expired_attempt.additional_call_eligible_at is not None
        assert expired_attempt.additional_call_eligible_at.astimezone(UTC) == ordinary_deadline
        expired_appointment = session.get(DefenceAppointment, appointment_id)
        assert expired_appointment is not None
        assert expired_appointment.state == "CANCELLED"
        assert expired_appointment.cancel_reason == "SUBMISSION_DEADLINE_EXPIRED"
        assert expired_appointment.cancelled_by_user_id is None
        ordinary_committee = session.get(Committee, ordinary_committee_id)
        assert ordinary_committee is not None and ordinary_committee.status == "ACTIVE"

    with logged_in_client(app, world.student_emails[0], PASSWORD) as student:
        after_calendar = student.get("/api/v1/me/term-calendar")
        assert after_calendar.status_code == 200, after_calendar.text
        calls = after_calendar.json()["calls"]
        assert [call["kind"] for call in calls] == ["ORDINARY", "ADDITIONAL"]
        my_thesis = student.get("/api/v1/my-thesis")
        assert my_thesis.status_code == 200, my_thesis.text
        expired_submission = student.get(f"/api/v1/attempts/{ordinary_attempt_id}/submission")
        assert expired_submission.status_code == 200, expired_submission.text
        assert expired_submission.json()["active_version"]["id"] == ordinary_version_id

    additional = admin.post(
        f"/api/v1/registrar/theses/{world.thesis_ids[0]}/enrolment-confirmations",
        headers=admin_headers,
        json={
            "term_id": world.term1_id,
            "call_id": world.additional_call_id,
            "enrolment_source": "ADDITIONAL",
            "enrolled_on": date.today().isoformat(),
            "external_reference": "P36E2-ADD-EN",
        },
    )
    assert additional.status_code == 200, additional.text
    additional_attempt_id = additional.json()["id"]
    assert additional.json()["status"] == "ENROLLED"
    assert additional.json()["enrolment_source"] == "ADDITIONAL"
    assert additional.json()["term_enrolment_id"] == ordinary.json()["term_enrolment_id"]
    additional_run = _run_committee(
        admin,
        admin_headers,
        call_id=world.additional_call_id,
        attempt_id=additional_attempt_id,
        trigger="ADDITIONAL_CALL",
        scope="SINGLE_ATTEMPT",
    )
    assert additional_run["status"] == "COMPLETED", additional_run
    assert additional_run["reused_count"] == 1
    reused = additional_run["committees"][0]
    assert reused["attempt_id"] == additional_attempt_id
    assert reused["reused_from_committee_id"] == ordinary_committee_id

    additional_pdf = synthetic_pdf("P36E2-ADD")
    additional_aux = synthetic_auxiliary_zip("P36E2-ADD-AUX")
    with logged_in_client(app, world.student_emails[0], PASSWORD) as student:
        upload = upload_version(
            student,
            additional_attempt_id,
            manuscript=(
                additional_pdf.filename,
                additional_pdf.content,
                additional_pdf.media_type,
            ),
            auxiliary=(
                additional_aux.filename,
                additional_aux.content,
                additional_aux.media_type,
            ),
            idempotency_key="p36-e2-additional",
        )
        assert upload.status_code == 201, upload.text
        additional_version_id = upload.json()["version"]["id"]
        not_yet = student.get(f"/api/v1/attempts/{additional_attempt_id}/dossier")
        assert not_yet.status_code == 403, not_yet.text

    with logged_in_client(app, "p36e2.teacher@example.com", PASSWORD) as teacher:
        review = teacher.get(f"/api/v1/submission-versions/{additional_version_id}/review")
        assert review.status_code == 200, review.text
        assert (
            teacher.post(
                f"/api/v1/submission-versions/{additional_version_id}/checks",
                headers=csrf(teacher),
                json={"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
            ).status_code
            == 200
        )
        assert (
            teacher.post(
                f"/api/v1/submission-versions/{additional_version_id}/checks",
                headers=csrf(teacher),
                json={"check_type": "FORMAT", "outcome": "PASSED"},
            ).status_code
            == 200
        )
        scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
        dimensions = scheme_dimensions_for(database, scheme.id)
        draft = teacher.put(
            f"/api/v1/submission-versions/{additional_version_id}/evaluation",
            headers=csrf(teacher),
            json={"scores": full_scores(dimensions, score="9.00")},
        )
        assert draft.status_code == 200, draft.text
        submitted = teacher.post(
            f"/api/v1/submission-versions/{additional_version_id}/evaluation/submit",
            headers=csrf(teacher),
            json={"expected_version": draft.json()["version"]},
        )
        assert submitted.status_code == 200, submitted.text
        assert (
            teacher.put(
                f"/api/v1/submission-versions/{additional_version_id}/private-notice",
                headers=csrf(teacher),
                json={"content": "P36E2 additional committee notice"},
            ).status_code
            == 200
        )
        approved = teacher.post(
            f"/api/v1/submission-versions/{additional_version_id}/approve",
            headers=csrf(teacher),
            json=approval_payload(attempt_version(database, additional_attempt_id)),
        )
        assert approved.status_code == 200, approved.text
        assert approved.json()["attempt_status"] == "APPROVED_FOR_DEFENCE"
        assert approved.json()["submission_status"] == "LOCKED"

    with database.read_session() as session:
        grants = list(
            session.scalars(
                select(SubmissionAccessGrant).where(
                    SubmissionAccessGrant.attempt_id == additional_attempt_id,
                    SubmissionAccessGrant.revoked_at.is_(None),
                )
            ).all()
        )
        assert len(grants) == 3
        reused_committee = session.get(Committee, reused["id"])
        assert reused_committee is not None
        member_teacher_ids = set(
            session.scalars(
                select(CommitteeMember.teacher_id).where(
                    CommitteeMember.committee_id == reused_committee.id
                )
            ).all()
        )
        assert {grant.teacher_id for grant in grants} == member_teacher_ids

    member = next(item for item in members if item["email"].endswith("member0@example.com"))
    with logged_in_client(app, member["email"], PASSWORD) as committee_member:
        dossier = committee_member.get(f"/api/v1/attempts/{additional_attempt_id}/dossier")
        assert dossier.status_code == 200, dossier.text
        body = dossier.json()
        assert body["version"]["id"] == additional_version_id
        assert body["private_notice"]["content"] == "P36E2 additional committee notice"
        assert {item["file_kind"] for item in body["version"]["files"]} == {
            "MANUSCRIPT",
            "AUXILIARY",
        }
        assert "checks" not in body and "evaluation" not in body
        download = committee_member.get(
            f"/api/v1/attempts/{additional_attempt_id}/dossier/files/MANUSCRIPT"
        )
        assert download.status_code == 200, download.text
        assert download.content == additional_pdf.content

    make_clerk_admin(database, email="p36e2.clerkadmin@example.com")
    with logged_in_client(app, "p36e2.clerkadmin@example.com", PASSWORD) as clerk:
        access_log = clerk.get(f"/api/v1/submission-versions/{additional_version_id}/access-log")
        assert access_log.status_code == 200, access_log.text
        kinds = {item["access_kind"] for item in access_log.json()["items"]}
        assert {"REVIEW_VIEW", "DOSSIER_VIEW", "DOSSIER_FILE_DOWNLOAD"} <= kinds
