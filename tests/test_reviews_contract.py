"""P3.3 arithmetic, scheme-binding, validation, and authorization contracts."""

from __future__ import annotations

import json
from datetime import timedelta

from fastapi import FastAPI
from sqlalchemy import select

from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.roles import Permission, Role
from backend.modules.reference.models import Degree
from backend.modules.reviews.models import Evaluation, EvaluationScheme
from backend.platform.db import Database
from backend.shared.domain import DegreeLevel, ThesisAttemptStatus
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD, add_attempt
from tests.p32_support import csrf, logged_in_client
from tests.p33_support import (
    active_scheme,
    attempt_version,
    create_review_world,
    full_scores,
    make_plain_clerk,
    make_superuser,
    make_teacher,
    make_vice,
    scheme_dimensions_for,
    submit_evaluation,
    upload_submission_version,
)


def test_exact_half_up_score_and_scheme_binding_across_activation(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33A1", level=DegreeLevel.MASTER)
    make_superuser(database)
    version = upload_submission_version(app, world)
    version_id = version["id"]
    old_scheme = active_scheme(database, DegreeLevel.MASTER)
    dimensions = scheme_dimensions_for(database, old_scheme.id)
    scores = ["8.25", "7.50", "9.00", "8.00", "10.00", "6.50"]
    score_payload = [
        {"dimension_id": item["id"], "score": score}
        for item, score in zip(dimensions, scores, strict=True)
    ]
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        saved = teacher.put(
            f"/api/v1/submission-versions/{version_id}/evaluation",
            headers=csrf(teacher),
            json={"scores": score_payload},
        )
        assert saved.status_code == 200, saved.text
        evaluation = saved.json()
        assert evaluation["scheme_level"] == "MASTER"
        assert evaluation["evaluation_scheme_id"] == old_scheme.id

        # A new master scheme is activated while the draft remains bound to the old one.
        with logged_in_client(app, "p33.superuser@example.com", PASSWORD) as superuser:
            created = superuser.post(
                "/api/v1/admin/evaluation-schemes",
                headers=csrf(superuser),
                json={
                    "level": "MASTER",
                    "advisor_rubric": {
                        "title": "Master alternative",
                        "dimensions": [
                            {
                                "title": "Overall quality",
                                "description": "Holistic assessment",
                                "weight_percent": 100,
                            }
                        ],
                    },
                },
            )
            assert created.status_code == 201, created.text
            draft = created.json()
            activated = superuser.post(
                f"/api/v1/admin/evaluation-schemes/{draft['id']}/activate",
                headers=csrf(superuser),
                json={"version": draft["version"]},
            )
            assert activated.status_code == 200, activated.text
            assert activated.json()["status"] == "ACTIVE"

        submitted = teacher.post(
            f"/api/v1/submission-versions/{version_id}/evaluation/submit",
            headers=csrf(teacher),
            json={"expected_version": evaluation["version"]},
        )
        assert submitted.status_code == 200, submitted.text
        completed = submitted.json()
        assert completed["evaluation_scheme_id"] == old_scheme.id
        assert completed["score"] == "8.14"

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
        attempt = teacher.get(f"/api/v1/attempts/{world.attempt_id}").json()
        approved = teacher.post(
            f"/api/v1/submission-versions/{version_id}/approve",
            headers=csrf(teacher),
            json={"expected_attempt_version": attempt["version"]},
        )
        assert approved.status_code == 200, approved.text
        result = approved.json()
        assert result["evaluation"]["score"] == "8.14"
        assert result["evaluation"]["evaluation_scheme_id"] == old_scheme.id

    with database.read_session() as session:
        evaluation_row = session.scalar(
            select(Evaluation).where(Evaluation.submission_version_id == version_id)
        )
        assert evaluation_row is not None
        assert evaluation_row.snapshot_json is not None
        snapshot = json.loads(evaluation_row.snapshot_json)
        assert snapshot["scheme_id"] == old_scheme.id
        assert snapshot["scheme_version_number"] == 1
        assert snapshot["rubric_title"] == "Master advisor rubric"
        assert snapshot["rubric_kind"] == "ADVISOR"
        assert snapshot["computed_score"] == "8.14"
        assert snapshot["computed_score_hundredths"] == 814
        assert snapshot["rounding_rule"] == "HALF_UP"
        assert [item["weight_percent"] for item in snapshot["dimensions"]] == [
            15,
            30,
            20,
            15,
            10,
            10,
        ]
        new_scheme = session.scalar(
            select(EvaluationScheme).where(
                EvaluationScheme.level == "MASTER",
                EvaluationScheme.status == "ACTIVE",
            )
        )
        assert new_scheme is not None
        assert new_scheme.id != old_scheme.id


def test_evaluation_and_notice_validation_clear_and_scheme_rebind(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33A2")
    make_superuser(database)
    version = upload_submission_version(app, world)
    version_id = version["id"]
    scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
    dimensions = scheme_dimensions_for(database, scheme.id)
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        # Notice validation, save, stale update, clear, recreate.
        too_long = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"content": "x" * 2501},
        )
        assert too_long.status_code == 422, too_long.text
        control = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"content": "bad\x00value"},
        )
        assert control.status_code == 422, control.text
        max_notice = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"content": "x" * 2500},
        )
        assert max_notice.status_code == 200, max_notice.text
        assert len(max_notice.json()["notice"]["content"]) == 2500
        cleared_max = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={
                "expected_version": max_notice.json()["notice"]["version"],
                "content": "   ",
            },
        )
        assert cleared_max.status_code == 200, cleared_max.text
        assert cleared_max.json()["notice"] is None
        created = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"content": "  First note  "},
        )
        assert created.status_code == 200, created.text
        assert created.json()["notice"]["content"] == "First note"
        stale_notice = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"expected_version": 99, "content": "changed"},
        )
        assert stale_notice.status_code == 409, stale_notice.text
        cleared = teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(teacher),
            json={"expected_version": created.json()["notice"]["version"], "content": "   "},
        )
        assert cleared.status_code == 200, cleared.text
        assert cleared.json()["notice"] is None
        context = teacher.get(f"/api/v1/submission-versions/{version_id}/review")
        assert context.json()["private_notice"] is None

        # Score validation: unknown dimension, duplicate, negative, out-of-range.
        bad_payloads = [
            [{"dimension_id": "unknown", "score": "8.00"}],
            [
                {"dimension_id": dimensions[0]["id"], "score": "8.00"},
                {"dimension_id": dimensions[0]["id"], "score": "8.00"},
            ],
            [{"dimension_id": dimensions[0]["id"], "score": "-1.00"}],
            [{"dimension_id": dimensions[0]["id"], "score": "10.01"}],
            [{"dimension_id": dimensions[0]["id"], "score": "np"}],
        ]
        for scores in bad_payloads:
            response = teacher.put(
                f"/api/v1/submission-versions/{version_id}/evaluation",
                headers=csrf(teacher),
                json={"scores": scores},
            )
            assert response.status_code == 422, (scores, response.text)
            assert response.json()["code"] == "VALIDATION_ERROR"

        # Save, edit completed back to draft, resubmit.
        completed = submit_evaluation(teacher, version_id, dimensions, score="8.00")
        assert completed["status"] == "COMPLETED"
        edited = teacher.put(
            f"/api/v1/submission-versions/{version_id}/evaluation",
            headers=csrf(teacher),
            json={
                "expected_version": completed["version"],
                "scores": full_scores(dimensions, score="7.00"),
            },
        )
        assert edited.status_code == 200, edited.text
        assert edited.json()["status"] == "DRAFT"
        assert edited.json()["score"] is None
        idempotent = teacher.post(
            f"/api/v1/submission-versions/{version_id}/evaluation/submit",
            headers=csrf(teacher),
            json={"expected_version": edited.json()["version"]},
        )
        assert idempotent.status_code == 200, idempotent.text
        assert idempotent.json()["status"] == "COMPLETED"
        again = teacher.post(
            f"/api/v1/submission-versions/{version_id}/evaluation/submit",
            headers=csrf(teacher),
            json={"expected_version": idempotent.json()["version"]},
        )
        assert again.status_code == 200, again.text
        assert again.json()["score"] == "7.00"

        # New upload after a completed scheme activation still requires fresh records
        # and binds the new active scheme when an evaluation is created.
        with logged_in_client(app, "p33.superuser@example.com", PASSWORD) as superuser:
            created_scheme = superuser.post(
                "/api/v1/admin/evaluation-schemes",
                headers=csrf(superuser),
                json={
                    "level": "UNDERGRADUATE",
                    "advisor_rubric": {
                        "title": "Undergraduate new",
                        "dimensions": [
                            {
                                "title": "Single criterion",
                                "description": "Only criterion",
                                "weight_percent": 100,
                            }
                        ],
                    },
                },
            )
            draft = created_scheme.json()
            superuser.post(
                f"/api/v1/admin/evaluation-schemes/{draft['id']}/activate",
                headers=csrf(superuser),
                json={"version": draft["version"]},
            )

    from tests.p32_support import PDF_BYTES_REPLACEMENT

    with logged_in_client(app, world.student_email, world.student_password) as student:
        from tests.p32_support import upload_version

        replacement = upload_version(
            student,
            world.attempt_id,
            manuscript=("v2.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            expected_active_version_id=version_id,
            idempotency_key="p33-rebind",
        )
        assert replacement.status_code == 201, replacement.text
    new_version_id = replacement.json()["version"]["id"]
    new_scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
    new_dimensions = scheme_dimensions_for(database, new_scheme.id)
    assert len(new_dimensions) == 1
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        saved = teacher.put(
            f"/api/v1/submission-versions/{new_version_id}/evaluation",
            headers=csrf(teacher),
            json={"scores": full_scores(new_dimensions, score="9.25")},
        )
        assert saved.status_code == 200, saved.text
        assert saved.json()["evaluation_scheme_id"] == new_scheme.id

    with database.read_session() as session:
        degree = session.get(Degree, world.degree_id)
        assert degree is not None
        assert degree.level == DegreeLevel.UNDERGRADUATE.value


def test_review_authorization_queue_scope_and_operational_metadata(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33A3")
    make_teacher(database)
    make_plain_clerk(database)
    make_vice(database)
    version = upload_submission_version(app, world)
    version_id = version["id"]
    scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
    dimensions = scheme_dimensions_for(database, scheme.id)

    # Other teacher: queue empty and all review actions denied.
    with logged_in_client(app, "p33.other@example.com", PASSWORD) as other_teacher:
        queue = other_teacher.get("/api/v1/approver/submissions")
        assert queue.status_code == 200, queue.text
        assert queue.json()["total"] == 0
        assert (
            other_teacher.get(f"/api/v1/submission-versions/{version_id}/review").status_code == 403
        )
        denied_check = other_teacher.post(
            f"/api/v1/submission-versions/{version_id}/checks",
            headers=csrf(other_teacher),
            json={"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
        )
        assert denied_check.status_code == 403, denied_check.text
        denied_eval = other_teacher.put(
            f"/api/v1/submission-versions/{version_id}/evaluation",
            headers=csrf(other_teacher),
            json={"scores": full_scores(dimensions, score="8.00")},
        )
        assert denied_eval.status_code == 403, denied_eval.text
        denied_notice = other_teacher.put(
            f"/api/v1/submission-versions/{version_id}/private-notice",
            headers=csrf(other_teacher),
            json={"content": "Not allowed"},
        )
        assert denied_notice.status_code == 403, denied_notice.text
        denied_approve = other_teacher.post(
            f"/api/v1/submission-versions/{version_id}/approve",
            headers=csrf(other_teacher),
            json={"expected_attempt_version": attempt_version(database, world.attempt_id)},
        )
        assert denied_approve.status_code == 403, denied_approve.text

    # Student and plain clerk cannot read review content or review.
    with logged_in_client(app, world.student_email, world.student_password) as student:
        assert student.get(f"/api/v1/submission-versions/{version_id}/review").status_code == 403
        assert student.get("/api/v1/approver/submissions").status_code == 403
        assert student.get("/api/v1/evaluation-schemes").status_code == 403
        assert (
            student.post(
                f"/api/v1/submission-versions/{version_id}/checks",
                headers=csrf(student),
                json={"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
            ).status_code
            == 403
        )
        metadata = student.get(f"/api/v1/submission-versions/{version_id}")
        assert metadata.status_code == 200, metadata.text
        assert "evaluation" not in metadata.text
        assert "private_notice" not in metadata.text
        assert "checks" not in metadata.text

    with logged_in_client(app, "p33.clerk@example.com", PASSWORD) as clerk:
        assert clerk.get(f"/api/v1/submission-versions/{version_id}/review").status_code == 403
        assert (
            clerk.post(
                f"/api/v1/submission-versions/{version_id}/checks",
                headers=csrf(clerk),
                json={"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
            ).status_code
            == 403
        )
        metadata = clerk.get(f"/api/v1/submission-versions/{version_id}")
        assert metadata.status_code == 200, metadata.text
        assert "evaluation" not in metadata.text
        assert "private_notice" not in metadata.text
        assert clerk.get("/api/v1/evaluation-schemes").status_code == 200
        assert (
            clerk.get(f"/api/v1/submission-versions/{version_id}/exceptional-review").status_code
            == 403
        )

    with logged_in_client(app, "p33.vice@example.com", PASSWORD) as vice:
        assert vice.get(f"/api/v1/submission-versions/{version_id}/review").status_code == 403
        assert (
            vice.post(
                f"/api/v1/submission-versions/{version_id}/approve",
                headers=csrf(vice),
                json={"expected_attempt_version": attempt_version(database, world.attempt_id)},
            ).status_code
            == 403
        )
        exceptional_context = vice.get(
            f"/api/v1/submission-versions/{version_id}/exceptional-review"
        )
        assert exceptional_context.status_code == 200, exceptional_context.text
        assert vice.get("/api/v1/evaluation-schemes").status_code == 200

    # The current approver sees only their own queue item; call filter works.
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        queue = teacher.get(
            "/api/v1/approver/submissions",
            params={"call_id": world.ordinary_call_id},
        )
        assert queue.status_code == 200, queue.text
        assert queue.json()["total"] == 1
        filtered = teacher.get(
            "/api/v1/approver/submissions",
            params={"call_id": "missing-call"},
        )
        assert filtered.status_code == 200, filtered.text
        assert filtered.json()["total"] == 0
        assert (
            teacher.post(
                f"/api/v1/submission-versions/{version_id}/approve",
                headers=csrf(teacher),
                json={"expected_attempt_version": 999},
            ).status_code
            == 409
        )


def test_exceptional_later_attempt_guard_and_stale_expected_version(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P33A4")
    make_vice(database)
    version = upload_submission_version(app, world)
    version_id = version["id"]
    # The earlier attempt must be terminal before a later one may exist.
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        attempt.status = ThesisAttemptStatus.EXPIRED.value
        attempt.expired_at = utc_now()
        attempt.expiry_reason = "SUBMISSION_DEADLINE_PASSED"
        session.flush()
        add_attempt(
            session,
            world.submission.world,
            thesis_id=world.thesis_id,
            student_id=attempt.student_id,
            term_id=attempt.term_id,
            call_id=world.submission.world.additional_call_id,
            external_reference="P33A4-ADD",
            enrolment=None,
            at=utc_now() + timedelta(seconds=1),
        )
        session.flush()
    with logged_in_client(app, "p33.vice@example.com", PASSWORD) as vice:
        later = vice.get(f"/api/v1/submission-versions/{version_id}/exceptional-review")
        assert later.status_code == 409, later.text
        assert later.json()["code"] == "EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS"
        stale = vice.post(
            f"/api/v1/submission-versions/{version_id}/exceptional-approval",
            headers=csrf(vice),
            json={
                "reason_category": "OTHER",
                "reason": "Stale request.",
                "expected_attempt_version": 999,
            },
        )
        assert stale.status_code == 409, stale.text
        assert stale.json()["code"] == "STALE_VERSION"


def test_permission_grants_include_p3_3_roles() -> None:
    from backend.modules.identity.roles import permissions_for_roles

    assert Permission.SUBMISSION_REVIEW in permissions_for_roles({Role.TEACHER})
    assert Permission.CHECK_RECORD in permissions_for_roles({Role.TEACHER})
    assert Permission.SUBMISSION_APPROVE in permissions_for_roles({Role.TEACHER})
    assert Permission.SUBMISSION_CO_ADVISOR_READ in permissions_for_roles({Role.TEACHER})
    assert Permission.SUBMISSION_DOSSIER_READ in permissions_for_roles({Role.VICEDEAN})
    assert Permission.SUBMISSION_DOSSIER_DOWNLOAD in permissions_for_roles(
        {Role.DEGREE_COORDINATOR}
    )
    assert Permission.EVALUATION_SCHEME_READ in permissions_for_roles({Role.TEACHER})
    assert Permission.EVALUATION_SCHEME_READ in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.EVALUATION_SCHEME_READ in permissions_for_roles({Role.VICEDEAN})
    assert Permission.EVALUATION_SCHEME_WRITE in permissions_for_roles({Role.SUPERUSER})
    assert Permission.EVALUATION_SCHEME_WRITE not in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.EVALUATION_SCHEME_WRITE not in permissions_for_roles({Role.TEACHER})
    assert Permission.EVALUATION_SCHEME_WRITE not in permissions_for_roles({Role.VICEDEAN})
    assert Permission.SUBMISSION_REVIEW not in permissions_for_roles({Role.VICEDEAN})
    assert Permission.SUBMISSION_APPROVE not in permissions_for_roles({Role.VICEDEAN})
