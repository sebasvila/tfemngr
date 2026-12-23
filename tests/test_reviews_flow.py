"""P3.3 check, evaluation, notice, queue, and normal approval tests."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from types import SimpleNamespace

from fastapi import FastAPI
from sqlalchemy import func, select

from backend.modules.audit.models import AuditEvent
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.models import User
from backend.modules.identity.roles import Role, permissions_for_roles
from backend.modules.people.models import Person
from backend.modules.reviews.lifecycle import ApprovalLifecycleHook
from backend.modules.reviews.models import (
    CheckResult,
    Evaluation,
    PrivateApproverNotice,
)
from backend.modules.reviews.schemas import NormalApprovalRequest
from backend.modules.submissions.models import Submission
from backend.platform.db import Database
from backend.platform.errors import ProblemException
from backend.shared.domain import ApprovalKind, DegreeLevel, ThesisAttemptStatus
from backend.shared.time import utc_now
from tests.p32_support import PDF_BYTES_REPLACEMENT, csrf, logged_in_client, upload_version
from tests.p33_support import (
    active_scheme,
    attempt_version,
    create_review_world,
    prepare_review_ready,
    record_checks,
    scheme_dimensions_for,
    submit_evaluation,
    upload_submission_version,
)
from tests.support import count_selects


class RecordingApprovalHook(ApprovalLifecycleHook):
    def __init__(self) -> None:
        self.calls: list[tuple[str, ApprovalKind, str | None, str | None]] = []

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
        del session, at, ip_address
        self.calls.append((version.id, approval_kind, actor_user_id, request_id))


def test_review_queue_checks_evaluation_notice_and_normal_approval(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33A")
    hook = RecordingApprovalHook()
    app.state.review_service.approval_hook = hook
    version = upload_submission_version(app, world)
    version_id = version["id"]
    dimensions = scheme_dimensions_for(
        database,
        active_scheme(database, DegreeLevel.UNDERGRADUATE).id,
    )

    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        queue = teacher.get("/api/v1/approver/submissions")
        assert queue.status_code == 200, queue.text
        payload = queue.json()
        assert payload["total"] == 1
        item = payload["items"][0]
        assert item["submission_version_id"] == version_id
        assert item["checks_complete"] is False
        assert item["evaluation_status"] is None

        context = teacher.get(f"/api/v1/submission-versions/{version_id}/review")
        assert context.status_code == 200, context.text
        review = context.json()
        assert review["checks"] == []
        assert review["evaluation"] is None
        assert review["private_notice"] is None
        assert review["can_edit"] is True
        assert review["can_approve"] is False

        plagiarism = teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(teacher),
            json={
                "check_type": "PLAGIARISM",
                "outcome": "NO_ISSUE",
                "notes": "  checked manually  ",
            },
        )
        assert plagiarism.status_code == 200, plagiarism.text
        check_body = plagiarism.json()
        assert check_body["outcome"] == "NO_ISSUE"
        assert check_body["notes"] == "checked manually"
        assert check_body["recording_mode"] == "NORMAL"

        wrong_outcome = teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(teacher),
            json={"check_type": "FORMAT", "outcome": "NO_ISSUE"},
        )
        assert wrong_outcome.status_code == 422, wrong_outcome.text
        assert wrong_outcome.json()["code"] == "VALIDATION_ERROR"

        stale_check = teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(teacher),
            json={
                "check_type": "PLAGIARISM",
                "outcome": "NO_ISSUE",
                "expected_version": 99,
            },
        )
        assert stale_check.status_code == 409, stale_check.text
        assert stale_check.json()["code"] == "STALE_VERSION"

        text_check = teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(teacher),
            json={
                "check_type": "FORMAT",
                "outcome": "PASSED",
                "notes": "Layout accepted",
            },
        )
        assert text_check.status_code == 200, text_check.text

        partial = teacher.put(
            f"/api/v1/submission-versions/{version_id}/evaluation",
            headers=csrf(teacher),
            json={"scores": [{"dimension_id": dimensions[0]["id"], "score": "8.50"}]},
        )
        assert partial.status_code == 200, partial.text
        partial_body = partial.json()
        assert partial_body["status"] == "DRAFT"
        assert partial_body["score"] is None
        assert partial_body["dimensions"][0]["score"] == "8.50"
        assert partial_body["dimensions"][1]["score"] is None

        not_complete = teacher.post(
            f"/api/v1/submission-versions/{version_id}/evaluation/submit",
            headers=csrf(teacher),
            json={"expected_version": partial_body["version"]},
        )
        assert not_complete.status_code == 409, not_complete.text
        assert not_complete.json()["code"] == "SUBMISSION_REVIEW_INCOMPLETE"

        bad_score = teacher.put(
            f"/api/v1/submission-versions/{version_id}/evaluation",
            headers=csrf(teacher),
            json={
                "expected_version": partial_body["version"],
                "scores": [{"dimension_id": dimensions[0]["id"], "score": "8.555"}],
            },
        )
        assert bad_score.status_code == 422, bad_score.text
        assert bad_score.json()["code"] == "VALIDATION_ERROR"

        submitted = submit_evaluation(teacher, version_id, dimensions, score="8.50")
        assert submitted["status"] == "COMPLETED"
        assert submitted["completed_by_user_id"]

        notice = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"content": "Please note the strong validation chapter.\r\n"},
        )
        assert notice.status_code == 200, notice.text
        notice_body = notice.json()["notice"]
        assert notice_body["content"] == "Please note the strong validation chapter."
        assert notice_body["frozen_at"] is None

        context = teacher.get(f"/api/v1/submission-versions/{version_id}/review")
        assert context.status_code == 200, context.text
        review = context.json()
        assert review["can_approve"] is True
        assert review["evaluation"]["status"] == "COMPLETED"
        assert review["private_notice"]["content"] == notice_body["content"]

        attempt = teacher.get(f"/api/v1/attempts/{world.attempt_id}")
        assert attempt.status_code == 200, attempt.text
        approval = teacher.post(
            f"/api/v1/submission-versions/{version_id}/approve",
            headers=csrf(teacher),
            json={"expected_attempt_version": attempt.json()["version"]},
        )
        assert approval.status_code == 200, approval.text
        result = approval.json()
        assert result["approval_kind"] == "NORMAL"
        assert result["attempt_status"] == "APPROVED_FOR_DEFENCE"
        assert result["submission_status"] == "LOCKED"
        assert result["evaluation"]["status"] == "FROZEN"
        assert result["evaluation"]["score"] == "8.50"
        assert result["private_notice"]["frozen_at"] is not None
        assert result["exceptional_approval"] is None
        assert len(result["checks"]) == 2
        assert result["version"]["approved_at"] is not None

        locked_edit = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"expected_version": 2, "content": "changed"},
        )
        assert locked_edit.status_code == 409, locked_edit.text
        assert locked_edit.json()["code"] == "SUBMISSION_LOCKED"

    assert len(hook.calls) == 1
    assert hook.calls[0][0] == version_id
    assert hook.calls[0][1] is ApprovalKind.NORMAL

    with logged_in_client(app, world.student_email, world.student_password) as student:
        replacement = upload_version(
            student,
            world.attempt_id,
            manuscript=("v2.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            expected_active_version_id=version_id,
            idempotency_key="p33-replace",
        )
        assert replacement.status_code == 409, replacement.text
        assert replacement.json()["code"] == "SUBMISSION_LOCKED"

    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        submission = session.scalar(
            select(Submission).where(Submission.attempt_id == world.attempt_id)
        )
        evaluation = session.scalar(
            select(Evaluation).where(Evaluation.submission_version_id == version_id)
        )
        checks = list(
            session.scalars(
                select(CheckResult).where(CheckResult.submission_version_id == version_id)
            ).all()
        )
        notice_row = session.scalar(
            select(PrivateApproverNotice).where(
                PrivateApproverNotice.submission_version_id == version_id
            )
        )
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
        assert submission is not None and submission.status == "LOCKED"
        assert evaluation is not None and evaluation.status == "FROZEN"
        assert evaluation.snapshot_json is not None
        assert "HALF_UP" in evaluation.snapshot_json
        assert len(checks) == 2
        assert notice_row is not None and notice_row.frozen_at is not None
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert "submission.version.approved" in actions
        assert "submission.evaluation.frozen" in actions
        assert "submission.private_notice.frozen" in actions
        assert "submission.review.viewed" in actions


def test_fresh_review_records_required_for_replacement_and_deadline_boundaries(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33B")
    version1 = upload_submission_version(app, world)
    scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
    dimensions = scheme_dimensions_for(database, scheme.id)
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        record_checks(teacher, version1["id"])
        submit_evaluation(teacher, version1["id"], dimensions, score="7.00")

        with logged_in_client(app, world.student_email, world.student_password) as student:
            second = upload_version(
                student,
                world.attempt_id,
                manuscript=("v2.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
                expected_active_version_id=version1["id"],
                idempotency_key="p33-replace-open",
            )
            assert second.status_code == 201, second.text
        version2_id = second.json()["version"]["id"]

        context = teacher.get(f"/api/v1/submission-versions/{version2_id}/review")
        assert context.status_code == 200, context.text
        review = context.json()
        assert review["checks"] == []
        assert review["evaluation"] is None
        assert review["can_approve"] is False
        assert review["can_edit"] is True

        old_context = teacher.get(f"/api/v1/submission-versions/{version1['id']}/review")
        assert old_context.status_code == 200, old_context.text
        old_review = old_context.json()
        assert len(old_review["checks"]) == 2
        assert old_review["evaluation"]["status"] == "COMPLETED"
        assert old_review["can_edit"] is False

        # Superseded version cannot receive new declarations.
        superseded = teacher.post(
            f"/api/v1/submission-versions/{version1['id']}/checks",
            headers=csrf(teacher),
            json={
                "check_type": "PLAGIARISM",
                "outcome": "NO_ISSUE",
                "expected_version": 1,
            },
        )
        assert superseded.status_code == 409, superseded.text
        assert superseded.json()["code"] == "SUBMISSION_VERSION_NOT_ACTIVE"

        # Make the replacement complete, then move the deadline to exact equality.
        record_checks(teacher, version2_id)
        submit_evaluation(teacher, version2_id, dimensions, score="8.00")
        from tests.p33_support import set_deadline

        exact = utc_now().replace(microsecond=0)
        set_deadline(database, world.ordinary_call_id, exact)
        attempt = teacher.get(f"/api/v1/attempts/{world.attempt_id}").json()
        app.state.review_service._clock = lambda: exact
        try:
            denied = teacher.post(
                f"/api/v1/submission-versions/{version2_id}/approve",
                headers=csrf(teacher),
                json={"expected_attempt_version": attempt["version"]},
            )
        finally:
            app.state.review_service._clock = None
        assert denied.status_code == 409, denied.text
        assert denied.json()["code"] == "APPROVAL_DEADLINE_PASSED"
        set_deadline(database, world.ordinary_call_id, exact + timedelta(hours=1))
        approved = teacher.post(
            f"/api/v1/submission-versions/{version2_id}/approve",
            headers=csrf(teacher),
            json={"expected_attempt_version": attempt["version"]},
        )
        assert approved.status_code == 200, approved.text


def _teacher_actor(database: Database, email: str) -> Actor:
    with database.read_session() as session:
        user = session.scalar(
            select(User).join(Person, Person.id == User.person_id).where(Person.email == email)
        )
        assert user is not None
        snapshot = SimpleNamespace(id=user.id, person_id=user.person_id)
    roles = frozenset({Role.TEACHER})
    return Actor(
        user=snapshot,  # type: ignore[arg-type]
        session=SimpleNamespace(),  # type: ignore[arg-type]
        roles=roles,
        permissions=permissions_for_roles(roles),
    )


def test_missing_prerequisites_and_check_update_validation(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33D")
    version = upload_submission_version(app, world)
    version_id = version["id"]
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        missing = teacher.post(
            f"/api/v1/submission-versions/{version_id}/approve",
            headers=csrf(teacher),
            json={"expected_attempt_version": attempt_version(database, world.attempt_id)},
        )
        assert missing.status_code == 409, missing.text
        body = missing.json()
        assert body["code"] == "SUBMISSION_REVIEW_INCOMPLETE"
        fields = {item["field"] for item in body["errors"]}
        assert {"checks.PLAGIARISM", "checks.FORMAT", "body.evaluation"} <= fields

        created = teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(teacher),
            json={"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
        )
        assert created.status_code == 200, created.text
        created_body = created.json()
        updated = teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(teacher),
            json={
                "check_type": "PLAGIARISM",
                "outcome": "NO_ISSUE",
                "notes": "Updated notes",
                "expected_version": created_body["version"],
            },
        )
        assert updated.status_code == 200, updated.text
        assert updated.json()["notes"] == "Updated notes"
        assert updated.json()["version"] == created_body["version"] + 1

        too_long = teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(teacher),
            json={
                "check_type": "FORMAT",
                "outcome": "PASSED",
                "notes": "x" * 321,
            },
        )
        assert too_long.status_code == 422, too_long.text
        assert too_long.json()["code"] == "VALIDATION_ERROR"
        max_notes = teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(teacher),
            json={
                "check_type": "FORMAT",
                "outcome": "PASSED",
                "notes": "y" * 320,
            },
        )
        assert max_notes.status_code == 200, max_notes.text
        assert len(max_notes.json()["notes"]) == 320

    service = app.state.review_service
    actor = _teacher_actor(database, world.teacher_email)
    with count_selects(service.database) as statements:
        queue = service.list_approver_submissions(
            actor,
            call_id=None,
            limit=25,
            offset=0,
        )
    assert queue.total == 1
    assert 1 <= len(statements) <= 8


def test_concurrent_normal_approvals_have_exactly_one_winner(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33C")
    version = prepare_review_ready(app, world, database)
    version_id = version["id"]
    service = app.state.review_service
    actor = _teacher_actor(database, world.teacher_email)
    expected_version = attempt_version(database, world.attempt_id)
    barrier = Barrier(2)

    def worker(request_id: str):
        barrier.wait(timeout=15)
        try:
            result = service.approve_normal(
                actor,
                version_id,
                NormalApprovalRequest(expected_attempt_version=expected_version),
                RequestContext(request_id=request_id, ip_address="127.0.0.1"),
            )
            return ("ok", result.approval_kind.value)
        except ProblemException as exc:
            return ("error", exc.status_code, exc.code.value)

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(
            executor.map(
                worker,
                ["concurrent-approval-a", "concurrent-approval-b"],
            )
        )
    assert sorted(item[0] for item in outcomes) == ["error", "ok"]
    error = next(item for item in outcomes if item[0] == "error")
    assert error[1] == 409
    assert error[2] in {
        "SUBMISSION_LOCKED",
        "ATTEMPT_TRANSITION_INVALID",
        "STALE_VERSION",
    }
    with database.read_session() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(
                    AuditEvent.action == "submission.version.approved",
                    AuditEvent.entity_id == version_id,
                )
            )
            == 1
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(Evaluation)
                .where(
                    Evaluation.submission_version_id == version_id,
                    Evaluation.status == "FROZEN",
                )
            )
            == 1
        )
