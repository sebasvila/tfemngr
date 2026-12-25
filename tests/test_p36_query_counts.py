"""P3.6 bounded-read query-count ceilings for Phase 3 read surfaces."""

from __future__ import annotations

from datetime import timedelta

from fastapi import FastAPI
from sqlalchemy import select

from backend.modules.dossier.models import SubmissionAccessLog
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.reference.models import DefenceCall
from backend.modules.submissions.models import Submission, SubmissionVersion
from backend.platform.db import Database
from backend.shared.domain import (
    CommitteeMemberRole,
    SubmissionAccessKind,
    SubmissionAccessRoleScope,
    SubmissionStatus,
    SubmissionVersionStatus,
    ThesisAttemptStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD, add_attempt, create_world
from tests.p32_support import create_submission_world, csrf, logged_in_client
from tests.p33_support import (
    approval_payload,
    attempt_version,
    create_review_world,
    make_clerk_admin,
    prepare_review_ready,
)
from tests.p34_support import add_committee, make_committee_teachers

HEADER = "X-TFEM-Query-Count"


def measured(client, path: str, params: dict[str, object] | None = None) -> int:
    response = client.get(path, params=params, headers={HEADER: "1"})
    assert response.status_code == 200, response.text
    return int(response.headers[HEADER])


def _seed_extra_open_submissions(
    database: Database,
    world,
    count: int,
) -> list[str]:
    attempt_ids: list[str] = []
    with database.write_session() as session:
        for index in range(count):
            thesis_id = world.thesis_ids[index]
            attempt = session.scalar(
                select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis_id)
            )
            if attempt is None:
                attempt, _enrolment = add_attempt(
                    session,
                    world,
                    thesis_id=thesis_id,
                    student_id=world.student_ids[index],
                    term_id=world.term1_id,
                    call_id=world.ordinary_call_id,
                    external_reference=f"P36-Q-{index + 1}",
                )
            now = utc_now()
            attempt.status = ThesisAttemptStatus.UNDER_REVIEW.value
            submission = Submission(
                id=new_uuid7_str(),
                attempt_id=attempt.id,
                status=SubmissionStatus.OPEN.value,
                version=1,
                created_at=now,
                updated_at=now,
            )
            session.add(submission)
            session.flush()
            session.add(
                SubmissionVersion(
                    id=new_uuid7_str(),
                    submission_id=submission.id,
                    version_number=1,
                    status=SubmissionVersionStatus.ACTIVE.value,
                    uploaded_by_user_id=None,
                    upload_idempotency_key=f"p36-q-upload-{index + 1}",
                    upload_fingerprint=(f"{index + 1:064x}")[-64:],
                    created_at=now,
                    superseded_at=None,
                    approved_at=None,
                )
            )
            session.flush()
            attempt_ids.append(attempt.id)
    return attempt_ids


def _seed_version_history(database: Database, submission_id: str, count: int) -> None:
    with database.write_session() as session:
        now = utc_now() - timedelta(days=2)
        for index in range(count, 0, -1):
            session.add(
                SubmissionVersion(
                    id=new_uuid7_str(),
                    submission_id=submission_id,
                    version_number=index + 1,
                    status=SubmissionVersionStatus.SUPERSEDED.value,
                    uploaded_by_user_id=None,
                    upload_idempotency_key=f"p36-version-history-{submission_id[:8]}-{index}",
                    upload_fingerprint=(f"{index:064x}")[-64:],
                    created_at=now,
                    superseded_at=now + timedelta(seconds=1),
                    approved_at=None,
                )
            )


def _seed_extra_attempts(
    database: Database,
    world,
    *,
    thesis_id: str,
    student_id: str,
    count: int,
    start: int = 1,
) -> None:
    with database.write_session() as session:
        ordinary = session.get(DefenceCall, world.ordinary_call_id)
        assert ordinary is not None
        for index in range(start, start + count):
            call = DefenceCall(
                term_id=ordinary.term_id,
                code=f"P36-QC-{index}",
                name=f"Query count call {index}",
                kind=ordinary.kind,
                submission_deadline=ordinary.submission_deadline,
                enrolment_opens_at=ordinary.enrolment_opens_at,
                enrolment_closes_at=ordinary.enrolment_closes_at,
                defence_starts_on=ordinary.defence_starts_on,
                defence_ends_on=ordinary.defence_ends_on,
                consecutive_service_limit=ordinary.consecutive_service_limit,
                max_simultaneous_defences=ordinary.max_simultaneous_defences,
                solver_time_limit_seconds=ordinary.solver_time_limit_seconds,
                issue_cutoff_weeks=ordinary.issue_cutoff_weeks,
                status=ordinary.status,
            )
            session.add(call)
            session.flush()
            add_attempt(
                session,
                world,
                thesis_id=thesis_id,
                student_id=student_id,
                term_id=world.term1_id,
                call_id=call.id,
                status=ThesisAttemptStatus.CANCELLED,
                external_reference=f"P36-QC-ATT-{index}",
            )


def test_student_and_submission_query_counts_stay_bounded(
    app: FastAPI,
    database: Database,
) -> None:
    sw = create_submission_world(database, prefix="P36S")
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        from tests.p32_support import upload_version

        uploaded = upload_version(student, sw.attempt_id, idempotency_key="p36-s-1")
        assert uploaded.status_code == 201, uploaded.text
        submission_id = uploaded.json()["version"]["submission_id"]

        one_calendar = measured(student, "/api/v1/me/term-calendar")
        assert one_calendar <= 25
        my_thesis_queries = measured(student, "/api/v1/my-thesis")
        assert my_thesis_queries <= 30
        one_thesis = measured(student, f"/api/v1/theses/{sw.thesis_id}")
        assert one_thesis <= 35
        submission_queries = measured(student, f"/api/v1/attempts/{sw.attempt_id}/submission")
        assert submission_queries <= 15
        one_version = measured(
            student,
            f"/api/v1/submissions/{submission_id}/versions",
            {"limit": 25, "offset": 0},
        )
        assert one_version <= 15

        _seed_version_history(database, submission_id, 24)
        many_versions = measured(
            student,
            f"/api/v1/submissions/{submission_id}/versions",
            {"limit": 25, "offset": 0},
        )
        assert many_versions <= 15
        assert many_versions <= one_version + 2

        # Calendar grows from one call to ten calls/attempts; thesis detail from
        # one attempt to 25 attempts. Both must stay bounded.
        _seed_extra_attempts(
            database,
            sw.world,
            thesis_id=sw.thesis_id,
            student_id=sw.world.student_ids[0],
            count=10,
        )
        many_calendar = measured(student, "/api/v1/me/term-calendar")
        assert many_calendar <= 25
        assert many_calendar <= one_calendar + 2
        _seed_extra_attempts(
            database,
            sw.world,
            thesis_id=sw.thesis_id,
            student_id=sw.world.student_ids[0],
            count=14,
            start=11,
        )
        many_thesis = measured(student, f"/api/v1/theses/{sw.thesis_id}")
        assert many_thesis <= 35
        assert many_thesis <= one_thesis + 2


def test_approver_queue_and_review_query_counts_stay_bounded(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P36A")
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        version = prepare_review_ready(
            app,
            world,
            database,
            notice="Query count notice",
        )
        one_submission = measured(
            teacher,
            "/api/v1/approver/submissions",
            {"limit": 25, "offset": 0},
        )
        assert one_submission <= 25
        status_queries = measured(teacher, f"/api/v1/attempts/{world.attempt_id}/submission")
        assert status_queries <= 15
        versions_queries = measured(
            teacher,
            f"/api/v1/submissions/{version['submission_id']}/versions",
            {"limit": 25, "offset": 0},
        )
        assert versions_queries <= 15

        extra_world = create_world(database, prefix="P36B", students=24)
        # Reuse review world's teacher as approver for the remaining T2 entry points.
        with database.write_session() as session:
            from backend.modules.identity.models import User
            from backend.modules.people.models import Person, Teacher
            from backend.modules.theses.models import ThesisSupervisor

            teacher_user = session.scalar(
                select(User)
                .join(Person, Person.id == User.person_id)
                .where(Person.email == world.teacher_email)
            )
            teacher_row = (
                session.scalar(select(Teacher).where(Teacher.person_id == teacher_user.person_id))
                if teacher_user is not None
                else None
            )
            assert teacher_row is not None
            for thesis_id in extra_world.thesis_ids:
                existing = session.scalar(
                    select(ThesisSupervisor).where(
                        ThesisSupervisor.thesis_id == thesis_id,
                        ThesisSupervisor.role == "ADVISOR",
                    )
                )
                if existing is None:
                    session.add(
                        ThesisSupervisor(
                            thesis_id=thesis_id,
                            role="ADVISOR",
                            teacher_id=teacher_row.id,
                        )
                    )
                else:
                    existing.teacher_id = teacher_row.id
        _seed_extra_open_submissions(database, extra_world, 24)
        many_submissions = measured(
            teacher,
            "/api/v1/approver/submissions",
            {"limit": 25, "offset": 0},
        )
        assert many_submissions <= 25
        assert many_submissions <= one_submission + 2

        review_queries = measured(teacher, f"/api/v1/submission-versions/{version['id']}/review")
        assert review_queries <= 35


def test_dossier_and_access_log_query_counts_stay_bounded(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P36D")
    sw = world.submission
    members = make_committee_teachers(database, "P36D")
    committee_id = add_committee(
        database,
        attempt_id=world.attempt_id,
        term_id=sw.world.term1_id,
        call_id=world.ordinary_call_id,
        members=[
            (members[0]["teacher_id"], CommitteeMemberRole.PRESIDENT),
            (members[1]["teacher_id"], CommitteeMemberRole.FIRST_VOCAL),
            (members[2]["teacher_id"], CommitteeMemberRole.SECOND_VOCAL),
        ],
    )
    assert committee_id
    version = prepare_review_ready(app, world, database, notice="Dossier notice")
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        response = teacher.post(
            f"/api/v1/submission-versions/{version['id']}/approve",
            headers=csrf(teacher),
            json=approval_payload(attempt_version(database, world.attempt_id)),
        )
        assert response.status_code == 200, response.text

    with logged_in_client(app, members[0]["email"], PASSWORD) as committee_member:
        dossier_queries = measured(committee_member, f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert dossier_queries <= 35

    clerk_email = "p36d.clerkadmin@example.com"
    make_clerk_admin(database, email=clerk_email)
    with logged_in_client(app, clerk_email, PASSWORD) as clerk:
        one_access_log = measured(
            clerk,
            f"/api/v1/submission-versions/{version['id']}/access-log",
            {"limit": 25, "offset": 0},
        )
        assert one_access_log <= 20
        with database.write_session() as session:
            now = utc_now()
            for index in range(24):
                session.add(
                    SubmissionAccessLog(
                        occurred_at=now - timedelta(seconds=index),
                        actor_user_id=None,
                        attempt_id=world.attempt_id,
                        submission_id=version["submission_id"],
                        submission_version_id=version["id"],
                        file_object_id=None,
                        access_grant_id=None,
                        access_kind=SubmissionAccessKind.REVIEW_VIEW.value,
                        role_scope=SubmissionAccessRoleScope.CURRENT_APPROVER.value,
                        version_status=SubmissionVersionStatus.ACTIVE.value,
                        request_id=f"p36-q-{index}",
                        ip_address="127.0.0.1",
                    )
                )
        many_access_log = measured(
            clerk,
            f"/api/v1/submission-versions/{version['id']}/access-log",
            {"limit": 25, "offset": 0},
        )
        assert many_access_log <= 20
        assert many_access_log <= one_access_log + 2
        response = clerk.get(
            f"/api/v1/submission-versions/{version['id']}/access-log",
            params={"limit": 25, "offset": 0},
        )
        assert response.status_code == 200, response.text
        assert response.json()["items"]
        assert response.json()["total"] >= 24
