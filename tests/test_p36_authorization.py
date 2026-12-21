"""P3.6 consolidated Phase 3 permission matrix and object-access denials."""

from __future__ import annotations

from contextlib import ExitStack

from fastapi import FastAPI
from sqlalchemy import select

from backend.modules.committees.models import Committee
from backend.modules.dossier.models import SubmissionAccessGrant
from backend.modules.identity.roles import (
    ROLE_PERMISSIONS,
    Permission,
    Role,
    permissions_for_roles,
)
from backend.platform.db import Database
from backend.shared.domain import CommitteeMemberRole, CommitteeStatus
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD
from tests.p32_support import csrf, logged_in_client, upload_version
from tests.p33_support import (
    attempt_version,
    make_clerk_admin,
    make_plain_clerk,
    make_teacher,
    make_vice,
    prepare_review_ready,
    upload_submission_version,
)
from tests.p34_support import (
    add_committee,
    approve_normally,
    make_committee_teachers,
)
from tests.support import create_account

P3_PERMISSIONS = (
    "ENROLMENT_CONFIRM",
    "ENROLMENT_CANCEL",
    "TERM_ENROLMENT_READ",
    "TERM_ENROLMENT_CORRECTION",
    "TERM_CALENDAR_READ",
    "SUBMISSION_READ_SELF",
    "SUBMISSION_UPLOAD",
    "SUBMISSION_DOWNLOAD_SELF",
    "SUBMISSION_APPROVER_READ",
    "SUBMISSION_CO_ADVISOR_READ",
    "SUBMISSION_OPERATIONAL_READ",
    "SUBMISSION_REVIEW",
    "CHECK_RECORD",
    "SUBMISSION_APPROVE",
    "SUBMISSION_EXCEPTIONAL_APPROVAL",
    "EVALUATION_SCHEME_READ",
    "EVALUATION_SCHEME_WRITE",
    "SUBMISSION_DOSSIER_READ",
    "SUBMISSION_DOSSIER_DOWNLOAD",
    "SUBMISSION_ACCESS_LOG_READ",
    "COMMITTEE_READ",
    "COMMITTEE_RUN",
    "COMMITTEE_REPLACE",
)


def test_phase3_permission_matrix_matches_role_catalogue() -> None:
    p3 = {Permission[name] for name in P3_PERMISSIONS}
    expected: dict[Role, set[Permission]] = {
        Role.SUPERUSER: set(p3),
        Role.CLERK_ADMIN: {
            Permission.ENROLMENT_CONFIRM,
            Permission.ENROLMENT_CANCEL,
            Permission.TERM_ENROLMENT_READ,
            Permission.TERM_ENROLMENT_CORRECTION,
            Permission.SUBMISSION_OPERATIONAL_READ,
            Permission.EVALUATION_SCHEME_READ,
            Permission.SUBMISSION_ACCESS_LOG_READ,
            Permission.COMMITTEE_READ,
            Permission.COMMITTEE_RUN,
            Permission.COMMITTEE_REPLACE,
        },
        Role.CLERK_PLAIN: {
            Permission.ENROLMENT_CONFIRM,
            Permission.TERM_ENROLMENT_READ,
            Permission.SUBMISSION_OPERATIONAL_READ,
            Permission.EVALUATION_SCHEME_READ,
            Permission.COMMITTEE_READ,
            Permission.COMMITTEE_RUN,
        },
        Role.VICEDEAN: {
            Permission.TERM_ENROLMENT_READ,
            Permission.SUBMISSION_OPERATIONAL_READ,
            Permission.SUBMISSION_EXCEPTIONAL_APPROVAL,
            Permission.EVALUATION_SCHEME_READ,
            Permission.SUBMISSION_DOSSIER_READ,
            Permission.SUBMISSION_DOSSIER_DOWNLOAD,
            Permission.SUBMISSION_ACCESS_LOG_READ,
            Permission.COMMITTEE_READ,
        },
        Role.TEACHER: {
            Permission.TERM_ENROLMENT_READ,
            Permission.SUBMISSION_APPROVER_READ,
            Permission.SUBMISSION_CO_ADVISOR_READ,
            Permission.SUBMISSION_REVIEW,
            Permission.CHECK_RECORD,
            Permission.SUBMISSION_APPROVE,
            Permission.EVALUATION_SCHEME_READ,
            Permission.SUBMISSION_DOSSIER_READ,
            Permission.SUBMISSION_DOSSIER_DOWNLOAD,
            Permission.COMMITTEE_READ,
        },
        Role.DEGREE_COORDINATOR: {
            Permission.SUBMISSION_DOSSIER_READ,
            Permission.SUBMISSION_DOSSIER_DOWNLOAD,
            Permission.COMMITTEE_READ,
        },
        Role.STUDENT: {
            Permission.TERM_ENROLMENT_READ,
            Permission.TERM_CALENDAR_READ,
            Permission.SUBMISSION_READ_SELF,
            Permission.SUBMISSION_UPLOAD,
            Permission.SUBMISSION_DOWNLOAD_SELF,
            Permission.COMMITTEE_READ,
        },
    }
    for role in Role:
        effective = permissions_for_roles({role}) & p3
        assert effective == expected[role], role
        assert (ROLE_PERMISSIONS[role] & p3) == expected[role], role


def _build_approved_world(app: FastAPI, database: Database):
    from tests.p33_support import create_review_world

    world = create_review_world(database, prefix="P36AZA")
    committee_teachers = make_committee_teachers(database, "P36AZA")
    committee_id = add_committee(
        database,
        attempt_id=world.attempt_id,
        term_id=world.submission.world.term1_id,
        call_id=world.ordinary_call_id,
        members=[
            (item["teacher_id"], CommitteeMemberRole(item["role"])) for item in committee_teachers
        ],
    )
    version = prepare_review_ready(app, world, database, notice="P36AZ authorization notice")
    approve_normally(app, database, world, version["id"])
    return world, version, committee_id, committee_teachers


def _role_clients(app: FastAPI, database: Database, world, review_world, superuser_client):
    clerk_admin_email = "p36az.clerkadmin@example.com"
    clerk_plain_email = "p36az.clerk@example.com"
    vice_email = "p36az.vice@example.com"
    coordinator_email = "p36az.coord@example.com"
    other_teacher_email = "p36az.otherteacher@example.com"
    other_student_email = "p36az.otherstudent@example.com"
    make_clerk_admin(database, email=clerk_admin_email)
    make_plain_clerk(database, email=clerk_plain_email)
    make_vice(database, email=vice_email)
    make_teacher(database, email=other_teacher_email)
    create_account(
        database,
        email=coordinator_email,
        password=PASSWORD,
        roles=(Role.TEACHER, Role.DEGREE_COORDINATOR),
    )
    create_account(
        database,
        email=other_student_email,
        password=PASSWORD,
        roles=(Role.STUDENT,),
    )
    admin, _headers, _secret = superuser_client
    stack = ExitStack()
    clients = {
        Role.SUPERUSER: admin,
        Role.CLERK_ADMIN: stack.enter_context(logged_in_client(app, clerk_admin_email, PASSWORD)),
        Role.CLERK_PLAIN: stack.enter_context(logged_in_client(app, clerk_plain_email, PASSWORD)),
        Role.VICEDEAN: stack.enter_context(logged_in_client(app, vice_email, PASSWORD)),
        Role.TEACHER: stack.enter_context(
            logged_in_client(app, world.teacher_email, world.teacher_password)
        ),
        Role.DEGREE_COORDINATOR: stack.enter_context(
            logged_in_client(app, coordinator_email, PASSWORD)
        ),
        Role.STUDENT: stack.enter_context(
            logged_in_client(app, world.student_email, world.student_password)
        ),
    }
    extras = {
        "other_teacher": stack.enter_context(logged_in_client(app, other_teacher_email, PASSWORD)),
        "other_student": stack.enter_context(logged_in_client(app, other_student_email, PASSWORD)),
        "review_teacher": stack.enter_context(
            logged_in_client(
                app,
                review_world.teacher_email,
                review_world.teacher_password,
            )
        ),
    }
    return stack, clients, extras


def test_phase3_endpoint_matrix_across_seven_roles(
    app: FastAPI,
    database: Database,
    superuser_client,
) -> None:
    world, version, _committee_id, _committee_teachers = _build_approved_world(
        app,
        database,
    )
    from tests.p33_support import create_review_world

    review_world = create_review_world(database, prefix="P36AZR")
    review_version = upload_submission_version(
        app,
        review_world,
        idempotency_key="p36az-review",
    )
    stack, clients, _extras = _role_clients(
        app,
        database,
        world,
        review_world,
        superuser_client,
    )
    try:
        from tests.p33_support import create_review_world

        removal_world = create_review_world(database, prefix="P36AZC")
        clerk_removal_world = create_review_world(database, prefix="P36AZC2")
        with database.read_session() as session:
            from backend.modules.enrolment.models import ThesisAttempt

            removal_attempt = session.get(ThesisAttempt, removal_world.attempt_id)
            clerk_removal_attempt = session.get(ThesisAttempt, clerk_removal_world.attempt_id)
            assert removal_attempt is not None and clerk_removal_attempt is not None
            removal_enrolment_id = removal_attempt.term_enrolment_id
            clerk_removal_enrolment_id = clerk_removal_attempt.term_enrolment_id
        removal_expected = {
            Role.SUPERUSER: 200,
            Role.CLERK_ADMIN: 200,
            Role.CLERK_PLAIN: 403,
            Role.VICEDEAN: 403,
            Role.TEACHER: 403,
            Role.DEGREE_COORDINATOR: 403,
            Role.STUDENT: 403,
        }
        for role, client in clients.items():
            enrolment_id = (
                clerk_removal_enrolment_id if role is Role.CLERK_ADMIN else removal_enrolment_id
            )
            response = client.post(
                f"/api/v1/term-enrolments/{enrolment_id}/remove",
                headers=csrf(client),
                json={"reason": "P36AZ matrix removal", "version": 1},
            )
            assert response.status_code == removal_expected[role], (
                role,
                response.status_code,
                response.text,
            )

        expected_matrix = {
            "evaluation-schemes": {
                Role.SUPERUSER: 200,
                Role.CLERK_ADMIN: 200,
                Role.CLERK_PLAIN: 200,
                Role.VICEDEAN: 200,
                Role.TEACHER: 200,
                Role.DEGREE_COORDINATOR: 200,
                Role.STUDENT: 403,
            },
            "approver-queue": {
                Role.SUPERUSER: 200,
                Role.CLERK_ADMIN: 403,
                Role.CLERK_PLAIN: 403,
                Role.VICEDEAN: 200,
                Role.TEACHER: 200,
                Role.DEGREE_COORDINATOR: 200,
                Role.STUDENT: 403,
            },
            "submission-metadata": {
                Role.SUPERUSER: 200,
                Role.CLERK_ADMIN: 200,
                Role.CLERK_PLAIN: 200,
                Role.VICEDEAN: 200,
                Role.TEACHER: 200,
                Role.DEGREE_COORDINATOR: 403,
                Role.STUDENT: 200,
            },
            "review-context": {
                Role.SUPERUSER: 403,
                Role.CLERK_ADMIN: 403,
                Role.CLERK_PLAIN: 403,
                Role.VICEDEAN: 403,
                Role.TEACHER: 200,
                Role.DEGREE_COORDINATOR: 403,
                Role.STUDENT: 403,
            },
            "dossier": {
                Role.SUPERUSER: 403,
                Role.CLERK_ADMIN: 403,
                Role.CLERK_PLAIN: 403,
                Role.VICEDEAN: 200,
                Role.TEACHER: 403,
                Role.DEGREE_COORDINATOR: 403,
                Role.STUDENT: 403,
            },
            "access-log": {
                Role.SUPERUSER: 200,
                Role.CLERK_ADMIN: 200,
                Role.CLERK_PLAIN: 403,
                Role.VICEDEAN: 200,
                Role.TEACHER: 403,
                Role.DEGREE_COORDINATOR: 403,
                Role.STUDENT: 403,
            },
            "download": {
                Role.SUPERUSER: 403,
                Role.CLERK_ADMIN: 403,
                Role.CLERK_PLAIN: 403,
                Role.VICEDEAN: 403,
                Role.TEACHER: 200,
                Role.DEGREE_COORDINATOR: 403,
                Role.STUDENT: 200,
            },
            "exceptional-review": {
                Role.SUPERUSER: 403,
                Role.CLERK_ADMIN: 403,
                Role.CLERK_PLAIN: 403,
                Role.VICEDEAN: 200,
                Role.TEACHER: 403,
                Role.DEGREE_COORDINATOR: 403,
                Role.STUDENT: 403,
            },
        }
        urls = {
            "evaluation-schemes": "/api/v1/evaluation-schemes",
            "approver-queue": "/api/v1/approver/submissions",
            "submission-metadata": f"/api/v1/attempts/{world.attempt_id}/submission",
            "review-context": (f"/api/v1/submission-versions/{version['id']}/review"),
            "dossier": f"/api/v1/attempts/{world.attempt_id}/dossier",
            "access-log": (f"/api/v1/submission-versions/{version['id']}/access-log"),
            "download": (f"/api/v1/submission-versions/{version['id']}/files/MANUSCRIPT"),
            "exceptional-review": (
                f"/api/v1/submission-versions/{review_version['id']}/exceptional-review"
            ),
        }
        for key, url in urls.items():
            for role, client in clients.items():
                response = client.get(url)
                assert response.status_code == expected_matrix[key][role], (
                    key,
                    role,
                    response.status_code,
                    response.text,
                )
    finally:
        stack.close()


def test_phase3_object_access_and_mutation_denials(
    app: FastAPI,
    database: Database,
    superuser_client,
) -> None:
    world, version, committee_id, committee_teachers = _build_approved_world(
        app,
        database,
    )
    from tests.p33_support import create_review_world

    review_world = create_review_world(database, prefix="P36AZR2")
    review_version = prepare_review_ready(
        app,
        review_world,
        database,
        notice="P36AZ review notice",
    )
    stack, clients, extras = _role_clients(
        app,
        database,
        world,
        review_world,
        superuser_client,
    )
    try:
        other_student = extras["other_student"]
        for url in (
            f"/api/v1/attempts/{world.attempt_id}/submission",
            f"/api/v1/submissions/{version['submission_id']}/versions",
            f"/api/v1/submission-versions/{version['id']}",
            f"/api/v1/submission-versions/{version['id']}/files/MANUSCRIPT",
        ):
            denied = other_student.get(url)
            assert denied.status_code == 403, (url, denied.text)
        assert other_student.get("/api/v1/my-thesis").json() is None

        other_teacher = extras["other_teacher"]
        queue = other_teacher.get("/api/v1/approver/submissions")
        assert queue.status_code == 200
        assert queue.json()["total"] == 0
        for method, url, payload in (
            ("get", f"/api/v1/submission-versions/{review_version['id']}/review", None),
            (
                "post",
                f"/api/v1/submission-versions/{review_version['id']}/checks",
                {"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
            ),
            (
                "put",
                f"/api/v1/submission-versions/{review_version['id']}/evaluation",
                {"scores": []},
            ),
            (
                "put",
                f"/api/v1/submission-versions/{review_version['id']}/private-notice",
                {"content": "Not allowed"},
            ),
            (
                "post",
                f"/api/v1/submission-versions/{review_version['id']}/approve",
                {"expected_attempt_version": attempt_version(database, review_world.attempt_id)},
            ),
        ):
            if method == "get":
                response = other_teacher.get(url)
            else:
                response = getattr(other_teacher, method)(
                    url,
                    headers=csrf(other_teacher),
                    json=payload,
                )
            assert response.status_code == 403, (url, response.text)

        clerk_admin = clients[Role.CLERK_ADMIN]
        clerk_plain = clients[Role.CLERK_PLAIN]
        for clerk in (clerk_admin, clerk_plain):
            assert (
                clerk.post(
                    f"/api/v1/submission-versions/{review_version['id']}/checks",
                    headers=csrf(clerk),
                    json={"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
                ).status_code
                == 403
            )
            assert (
                clerk.post(
                    f"/api/v1/submission-versions/{review_version['id']}/approve",
                    headers=csrf(clerk),
                    json={
                        "expected_attempt_version": attempt_version(
                            database, review_world.attempt_id
                        )
                    },
                ).status_code
                == 403
            )
            assert (
                upload_version(
                    clerk,
                    review_world.attempt_id,
                    manuscript=("clerk.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf"),
                    idempotency_key=f"p36az-clerk-{clerk is clerk_admin}",
                ).status_code
                == 403
            )

        exceptional_payload = {
            "reason_category": "APPROVER_UNAVAILABLE",
            "reason": "P36AZ exceptional approval authorization check.",
            "expected_attempt_version": attempt_version(database, review_world.attempt_id),
        }
        for role in (
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
            Role.TEACHER,
            Role.DEGREE_COORDINATOR,
            Role.STUDENT,
        ):
            client = clients[role]
            denied = client.post(
                f"/api/v1/submission-versions/{review_version['id']}/exceptional-approval",
                headers=csrf(client),
                json=exceptional_payload,
            )
            assert denied.status_code == 403, (role, denied.text)
        vice = clients[Role.VICEDEAN]
        approved_exceptionally = vice.post(
            f"/api/v1/submission-versions/{review_version['id']}/exceptional-approval",
            headers=csrf(vice),
            json=exceptional_payload,
        )
        assert approved_exceptionally.status_code == 200, approved_exceptionally.text
        assert approved_exceptionally.json()["approval_kind"] == "EXCEPTIONAL"

        member0 = committee_teachers[0]
        member1 = committee_teachers[1]
        with logged_in_client(app, member0["email"], PASSWORD) as member0_client:
            allowed = member0_client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
            assert allowed.status_code == 200, allowed.text
            with database.write_session() as session:
                grant = session.scalar(
                    select(SubmissionAccessGrant).where(
                        SubmissionAccessGrant.attempt_id == world.attempt_id,
                        SubmissionAccessGrant.teacher_id == member1["teacher_id"],
                        SubmissionAccessGrant.revoked_at.is_(None),
                    )
                )
                assert grant is not None
                grant.revoked_at = utc_now()
                grant.revocation_reason = "COMMITTEE_REPLACEMENT"
                grant.revoked_by_user_id = grant.granted_by_user_id
        with logged_in_client(app, member1["email"], PASSWORD) as member1_client:
            revoked = member1_client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
            assert revoked.status_code == 403, revoked.text

        replacement_teachers = make_committee_teachers(database, "P36AZB")
        with database.write_session() as session:
            committee = session.get(Committee, committee_id)
            assert committee is not None
            committee.status = CommitteeStatus.SUPERSEDED.value
        add_committee(
            database,
            attempt_id=world.attempt_id,
            term_id=world.submission.world.term1_id,
            call_id=world.ordinary_call_id,
            members=[
                (item["teacher_id"], CommitteeMemberRole(item["role"]))
                for item in replacement_teachers
            ],
        )
        with logged_in_client(app, member0["email"], PASSWORD) as member0_client:
            non_current = member0_client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
            assert non_current.status_code == 403, non_current.text
    finally:
        stack.close()
