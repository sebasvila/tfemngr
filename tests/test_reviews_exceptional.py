"""P3.3 exceptional Academic Administration approval tests."""

from __future__ import annotations

from datetime import timedelta

from fastapi import FastAPI
from sqlalchemy import select

from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.people.models import Teacher
from backend.modules.reviews.lifecycle import ApprovalLifecycleHook
from backend.modules.reviews.models import (
    CheckResult,
    Evaluation,
    ExceptionalApproval,
    PrivateApproverNotice,
)
from backend.modules.submissions.models import Submission
from backend.modules.theses.models import ThesisSupervisor
from backend.platform.db import Database
from backend.shared.domain import (
    ApprovalKind,
    DegreeLevel,
    SubmissionStatus,
    ThesisAttemptStatus,
)
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD, add_attempt
from tests.p32_support import csrf, logged_in_client
from tests.p33_support import (
    active_scheme,
    attempt_version,
    create_review_world,
    full_scores,
    make_superuser,
    make_teacher,
    make_vice,
    scheme_dimensions_for,
    set_deadline,
    upload_submission_version,
)


class RecordingApprovalHook(ApprovalLifecycleHook):
    def __init__(self) -> None:
        self.calls: list[tuple[str, ApprovalKind, str | None]] = []

    def on_approved(
        self,
        session,
        *,
        attempt,
        version,
        approval_kind,
        exceptional_approval,
        actor_user_id,
        at,
        request_id=None,
        ip_address=None,
    ) -> None:
        del session, attempt, at, request_id, ip_address
        self.calls.append(
            (
                version.id,
                approval_kind,
                exceptional_approval.id if exceptional_approval is not None else None,
            )
        )


def _mark_expired(database: Database, world) -> None:
    call_deadline = utc_now() - timedelta(hours=1)
    set_deadline(database, world.ordinary_call_id, call_deadline)
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        attempt.status = ThesisAttemptStatus.EXPIRED.value
        attempt.expired_at = call_deadline
        attempt.expiry_reason = "SUBMISSION_DEADLINE_PASSED"
        attempt.additional_call_eligible_at = call_deadline
        session.flush()


def _overview_thesis(app: FastAPI, email: str, thesis_id: str) -> dict[str, object]:
    with logged_in_client(app, email, PASSWORD) as client:
        response = client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL"},
        )
        assert response.status_code == 200, response.text
        items = {item["id"]: item for item in response.json()["items"]}
        assert thesis_id in items
        return dict(items[thesis_id])


def test_exceptional_overview_action_only_for_vicedean_eligible_candidates(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33OV")
    version = upload_submission_version(app, world)
    version_id = version["id"]
    make_vice(database)
    make_superuser(database)

    vice_item = _overview_thesis(app, "p33.vice@example.com", world.thesis_id)
    assert vice_item["visible_state"] == "UNDER_REVIEW"
    assert vice_item["exceptional_approval_version_id"] == version_id
    superuser_item = _overview_thesis(
        app,
        "p33.superuser@example.com",
        world.thesis_id,
    )
    assert superuser_item["exceptional_approval_version_id"] is None

    with database.write_session() as session:
        submission = session.scalar(
            select(Submission).where(Submission.attempt_id == world.attempt_id)
        )
        assert submission is not None
        submission.status = SubmissionStatus.LOCKED.value
        submission.locked_at = utc_now()
        session.flush()
    locked_item = _overview_thesis(app, "p33.vice@example.com", world.thesis_id)
    assert locked_item["exceptional_approval_version_id"] is None
    with database.write_session() as session:
        submission = session.scalar(
            select(Submission).where(Submission.attempt_id == world.attempt_id)
        )
        assert submission is not None
        submission.status = SubmissionStatus.OPEN.value
        submission.locked_at = None
        session.flush()

    _mark_expired(database, world)
    expired_item = _overview_thesis(app, "p33.vice@example.com", world.thesis_id)
    assert expired_item["visible_state"] == "CLOSED"
    assert expired_item["exceptional_approval_version_id"] == version_id

    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        add_attempt(
            session,
            world.submission.world,
            thesis_id=world.thesis_id,
            student_id=attempt.student_id,
            term_id=attempt.term_id,
            call_id=world.submission.world.additional_call_id,
            status=ThesisAttemptStatus.UNDER_REVIEW,
            external_reference="P33OV-ADD",
            enrolment=None,
            at=utc_now() + timedelta(seconds=1),
        )
        session.flush()
    later_item = _overview_thesis(app, "p33.vice@example.com", world.thesis_id)
    assert later_item["exceptional_approval_version_id"] is None


def test_exceptional_approval_reuses_valid_current_approver_records(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33E")
    version = upload_submission_version(app, world)
    version_id = version["id"]
    scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
    dimensions = scheme_dimensions_for(database, scheme.id)
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        for check_type, outcome in (
            ("PLAGIARISM", "NO_ISSUE"),
            ("FORMAT", "PASSED"),
        ):
            response = teacher.post(
                f"/api/v1/submission-versions/{version_id}/checks",
                headers=csrf(teacher),
                json={"check_type": check_type, "outcome": outcome},
            )
            assert response.status_code == 200, response.text
        saved = teacher.put(
            f"/api/v1/submission-versions/{version_id}/evaluation",
            headers=csrf(teacher),
            json={"scores": full_scores(dimensions, score="8.50")},
        )
        assert saved.status_code == 200, saved.text
        submitted = teacher.post(
            f"/api/v1/submission-versions/{version_id}/evaluation/submit",
            headers=csrf(teacher),
            json={"expected_version": saved.json()["version"]},
        )
        assert submitted.status_code == 200, submitted.text
        notice = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"content": "Drafted by the current approver."},
        )
        assert notice.status_code == 200, notice.text

    _mark_expired(database, world)
    app.state.review_service._clock = lambda: utc_now()
    approval_hook = RecordingApprovalHook()
    reconciliation_calls: list[str] = []
    app.state.review_service.approval_hook = approval_hook
    app.state.review_service.reconciliation_hook = lambda session, attempt: (
        reconciliation_calls.append(attempt.id)
    )
    make_vice(database)
    with logged_in_client(app, "p33.vice@example.com", PASSWORD) as vice:
        context = vice.get(f"/api/v1/submission-versions/{version_id}/exceptional-review")
        assert context.status_code == 200, context.text
        review = context.json()
        assert review["attempt_status"] == "EXPIRED"
        assert review["missing_check_types"] == []
        assert review["evaluation_reusable"] is True
        assert review["private_notice_reusable"] is True
        assert review["deadline_override"] is True
        assert review["original_approver_teacher_id"] is not None
        with database.read_session() as session:
            approver = session.get(Teacher, review["original_approver_teacher_id"])
            assert approver is not None
            approver_name = approver.person.display_name
        assert approver_name != review["original_approver_teacher_id"]
        assert review["original_approver_display_name"] == approver_name

        conflict_notice = vice.post(
            f"/api/v1/submission-versions/{version_id}/exceptional-approval",
            headers=csrf(vice),
            json={
                "reason_category": "APPROVER_UNAVAILABLE",
                "reason": "The approver is on leave.",
                "expected_attempt_version": review["attempt_version"],
                "private_notice": "A replacement notice.",
            },
        )
        assert conflict_notice.status_code == 409, conflict_notice.text
        assert conflict_notice.json()["code"] == "PRIVATE_NOTICE_EXISTS"

        approved = vice.post(
            f"/api/v1/submission-versions/{version_id}/exceptional-approval",
            headers=csrf(vice),
            json={
                "reason_category": "APPROVER_UNAVAILABLE",
                "reason": "  The approver is on leave.  ",
                "expected_attempt_version": review["attempt_version"],
            },
        )
        assert approved.status_code == 200, approved.text
        result = approved.json()
        assert result["approval_kind"] == "EXCEPTIONAL"
        assert result["attempt_status"] == "APPROVED_FOR_DEFENCE"
        assert result["submission_status"] == "LOCKED"
        assert result["exceptional_approval"]["reason_category"] == "APPROVER_UNAVAILABLE"
        assert result["exceptional_approval"]["reason"] == "The approver is on leave."
        assert result["exceptional_approval"]["previous_attempt_status"] == "EXPIRED"
        assert result["exceptional_approval"]["deadline_override"] is True
        assert result["exceptional_approval"]["approved_by_user_id"] is not None
        assert result["evaluation"]["status"] == "FROZEN"
        assert result["private_notice"]["frozen_at"] is not None
        assert result["private_notice"]["content"] == "Drafted by the current approver."

    assert len(approval_hook.calls) == 1
    assert approval_hook.calls[0][0] == version_id
    assert approval_hook.calls[0][1] is ApprovalKind.EXCEPTIONAL
    assert approval_hook.calls[0][2] is not None
    assert reconciliation_calls == [world.attempt_id]

    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        exception = session.scalar(
            select(ExceptionalApproval).where(
                ExceptionalApproval.submission_version_id == version_id
            )
        )
        checks = list(
            session.scalars(
                select(CheckResult).where(CheckResult.submission_version_id == version_id)
            ).all()
        )
        evaluation = session.scalar(
            select(Evaluation).where(Evaluation.submission_version_id == version_id)
        )
        notice_row = session.scalar(
            select(PrivateApproverNotice).where(
                PrivateApproverNotice.submission_version_id == version_id
            )
        )
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
        assert attempt.additional_call_eligible_at is None
        assert exception is not None
        assert exception.reason == "The approver is on leave."
        assert all(row.recording_mode == "NORMAL" for row in checks)
        assert all(row.exceptional_approval_id == exception.id for row in checks)
        assert evaluation is not None and evaluation.status == "FROZEN"
        assert evaluation.exceptional_approval_id == exception.id
        assert evaluation.snapshot_json is not None
        assert notice_row is not None and notice_row.frozen_at is not None
        assert notice_row.recording_mode == "NORMAL"
        assert notice_row.exceptional_approval_id == exception.id


def test_exceptional_review_reports_missing_original_approver_as_null(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33H")
    with database.write_session() as session:
        supervisor = session.scalar(
            select(ThesisSupervisor).where(ThesisSupervisor.thesis_id == world.thesis_id)
        )
        assert supervisor is not None
        session.delete(supervisor)
        session.flush()
    version = upload_submission_version(app, world)
    make_vice(database, email="p33.viceh@example.com")
    with logged_in_client(app, "p33.viceh@example.com", PASSWORD) as vice:
        context = vice.get(f"/api/v1/submission-versions/{version['id']}/exceptional-review")
        assert context.status_code == 200, context.text
        review = context.json()
        assert review["original_approver_teacher_id"] is None
        assert review["original_approver_display_name"] is None


def test_exceptional_records_missing_checks_draft_evaluation_and_notice(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33F")
    version = upload_submission_version(app, world)
    version_id = version["id"]
    scheme = active_scheme(database, DegreeLevel.MASTER)
    # Switch the thesis degree to MASTER so the evaluation binds the master scheme.
    from backend.modules.reference.models import Degree

    with database.write_session() as session:
        degree = session.get(Degree, world.degree_id)
        assert degree is not None
        degree.level = DegreeLevel.MASTER.value
        session.flush()
    dimensions = scheme_dimensions_for(database, scheme.id)
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        # Only one valid declaration is recorded.
        response = teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(teacher),
            json={"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
        )
        assert response.status_code == 200, response.text
        # Only a partial draft evaluation is recorded.
        draft = teacher.put(
            f"/api/v1/submission-versions/{version_id}/evaluation",
            headers=csrf(teacher),
            json={"scores": [{"dimension_id": dimensions[0]["id"], "score": "6.00"}]},
        )
        assert draft.status_code == 200, draft.text
        notice = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"content": "Existing draft notice"},
        )
        assert notice.status_code == 200, notice.text

    # Move the deadline behind now to exercise the post-deadline UNDER_REVIEW path.
    set_deadline(database, world.ordinary_call_id, utc_now() - timedelta(minutes=5))
    make_vice(database, email="p33.vice2@example.com")
    with logged_in_client(app, "p33.vice2@example.com", PASSWORD) as vice:
        context = vice.get(f"/api/v1/submission-versions/{version_id}/exceptional-review")
        assert context.status_code == 200, context.text
        review = context.json()
        assert review["missing_check_types"] == ["FORMAT"]
        assert review["evaluation_reusable"] is False
        assert review["private_notice_reusable"] is True
        assert review["deadline_override"] is True
        approved = vice.post(
            f"/api/v1/submission-versions/{version_id}/exceptional-approval",
            headers=csrf(vice),
            json={
                "reason_category": "ADMINISTRATIVE_CONTINGENCY",
                "reason": "Review could not be completed before the deadline.",
                "expected_attempt_version": review["attempt_version"],
                "checks": [
                    {
                        "check_type": "FORMAT",
                        "outcome": "PASSED",
                        "notes": "Checked by Academic Administration.",
                    }
                ],
                "evaluation": {
                    "scores": full_scores(dimensions, score="7.25"),
                },
            },
        )
        assert approved.status_code == 200, approved.text
        result = approved.json()
        assert result["exceptional_approval"]["deadline_override"] is True
        format_check = next(row for row in result["checks"] if row["check_type"] == "FORMAT")
        assert format_check["recording_mode"] == "EXCEPTIONAL"
        assert format_check["exceptional_approval_id"] is not None
        plagiarism_check = next(
            row for row in result["checks"] if row["check_type"] == "PLAGIARISM"
        )
        assert plagiarism_check["recording_mode"] == "NORMAL"
        assert (
            plagiarism_check["exceptional_approval_id"] == format_check["exceptional_approval_id"]
        )
        assert result["evaluation"]["completed_by_user_id"] is not None
        assert result["evaluation"]["status"] == "FROZEN"
        assert result["private_notice"]["content"] == "Existing draft notice"

    with database.read_session() as session:
        evaluation = session.scalar(
            select(Evaluation).where(Evaluation.submission_version_id == version_id)
        )
        assert evaluation is not None
        assert evaluation.completed_by_user_id is not None
        assert evaluation.snapshot_json is not None


def test_exceptional_authorization_eligibility_and_missing_records(
    app: FastAPI,
    database: Database,
    superuser_client,
) -> None:
    world = create_review_world(database, prefix="P33G")
    make_vice(database)
    make_teacher(database)
    version = upload_submission_version(app, world)
    version_id = version["id"]
    scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
    dimensions = scheme_dimensions_for(database, scheme.id)

    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        denied = teacher.post(
            f"/api/v1/submission-versions/{version_id}/exceptional-approval",
            headers=csrf(teacher),
            json={
                "reason_category": "OTHER",
                "reason": "Not allowed.",
                "expected_attempt_version": attempt_version(database, world.attempt_id),
            },
        )
        assert denied.status_code == 403, denied.text

    superuser, _headers, _secret = superuser_client
    denied_super = superuser.post(
        f"/api/v1/submission-versions/{version_id}/exceptional-approval",
        headers=csrf(superuser),
        json={
            "reason_category": "OTHER",
            "reason": "Superuser is not the vice-dean.",
            "expected_attempt_version": attempt_version(database, world.attempt_id),
        },
    )
    assert denied_super.status_code == 403, denied_super.text

    # A cancelled attempt with an active version is not eligible.
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        attempt.status = ThesisAttemptStatus.CANCELLED.value
        attempt.cancelled_at = utc_now()
        attempt.cancellation_reason = "Cancelled for test"
        session.flush()
    with logged_in_client(app, "p33.vice@example.com", PASSWORD) as vice:
        ineligible = vice.get(f"/api/v1/submission-versions/{version_id}/exceptional-review")
        assert ineligible.status_code == 409, ineligible.text
        assert ineligible.json()["code"] == "EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE"

    # Restore to UNDER_REVIEW and complete the exceptional payload from scratch.
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        attempt.status = ThesisAttemptStatus.UNDER_REVIEW.value
        attempt.cancelled_at = None
        attempt.cancellation_reason = None
        session.flush()
    with logged_in_client(app, "p33.vice@example.com", PASSWORD) as vice:
        context = vice.get(f"/api/v1/submission-versions/{version_id}/exceptional-review")
        assert context.status_code == 200, context.text
        review = context.json()
        assert set(review["missing_check_types"]) == {"PLAGIARISM", "FORMAT"}
        missing = vice.post(
            f"/api/v1/submission-versions/{version_id}/exceptional-approval",
            headers=csrf(vice),
            json={
                "reason_category": "OTHER",
                "reason": "No records were recorded by the approver.",
                "expected_attempt_version": review["attempt_version"],
            },
        )
        assert missing.status_code == 409, missing.text
        assert missing.json()["code"] == "SUBMISSION_REVIEW_INCOMPLETE"
        too_long_reason = vice.post(
            f"/api/v1/submission-versions/{version_id}/exceptional-approval",
            headers=csrf(vice),
            json={
                "reason_category": "OTHER",
                "reason": "r" * 301,
                "expected_attempt_version": review["attempt_version"],
                "checks": [
                    {"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
                    {"check_type": "FORMAT", "outcome": "PASSED", "notes": "n" * 301},
                ],
                "evaluation": {"scores": full_scores(dimensions, score="9.00")},
                "private_notice": "p" * 2501,
            },
        )
        assert too_long_reason.status_code == 422, too_long_reason.text
        fields = {item["field"] for item in too_long_reason.json()["errors"]}
        assert "body.reason" in fields
        approved = vice.post(
            f"/api/v1/submission-versions/{version_id}/exceptional-approval",
            headers=csrf(vice),
            json={
                "reason_category": "OTHER",
                "reason": "  " + "r" * 300 + "  ",
                "expected_attempt_version": review["attempt_version"],
                "checks": [
                    {"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
                    {
                        "check_type": "FORMAT",
                        "outcome": "PASSED",
                        "notes": "n" * 300,
                    },
                ],
                "evaluation": {"scores": full_scores(dimensions, score="9.00")},
                "private_notice": "p" * 2500,
            },
        )
        assert approved.status_code == 200, approved.text
        result = approved.json()
        assert result["checks"][0]["recording_mode"] == "EXCEPTIONAL"
        assert result["checks"][1]["recording_mode"] == "EXCEPTIONAL"
        assert len(result["checks"][1]["notes"]) == 300
        assert result["private_notice"]["recording_mode"] == "EXCEPTIONAL"
        assert result["private_notice"]["exceptional_approval_id"] is not None
        assert len(result["private_notice"]["content"]) == 2500
        assert result["evaluation"]["score"] == "9.00"
        assert result["exceptional_approval"]["deadline_override"] is False
        assert len(result["exceptional_approval"]["reason"]) == 300
