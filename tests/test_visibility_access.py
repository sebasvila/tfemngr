"""Advisor-relationship and academic-oversight visibility policy tests."""

from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy import select

from backend.modules.dossier.models import SubmissionAccessLog
from backend.modules.identity.roles import Role
from backend.modules.reference.models import Degree
from backend.modules.theses.models import ThesisSupervisor
from backend.platform.db import Database
from backend.shared.domain import (
    CommitteeMemberRole,
    SubmissionAccessKind,
    SubmissionAccessRoleScope,
    ThesisSupervisorRole,
)
from tests.p31_support import PASSWORD
from tests.p32_support import (
    PDF_BYTES,
    PDF_BYTES_REPLACEMENT,
    ZIP_BYTES,
    csrf,
    logged_in_client,
    upload_version,
)
from tests.p33_support import (
    attempt_version,
    create_review_world,
    prepare_review_ready,
)
from tests.p34_support import (
    add_committee,
    approve_normally,
    make_committee_teachers,
    teacher_identity,
)
from tests.support import create_account, set_role_scopes


def _add_co_advisor(database: Database, *, thesis_id: str, email: str) -> str:
    create_account(database, email=email, password=PASSWORD, roles=(Role.TEACHER,))
    teacher_id, _user_id = teacher_identity(database, email)
    with database.write_session() as session:
        session.add(
            ThesisSupervisor(
                thesis_id=thesis_id,
                role=ThesisSupervisorRole.CO_ADVISOR.value,
                teacher_id=teacher_id,
            )
        )
        session.flush()
    return teacher_id


def test_co_advisor_has_read_only_submission_file_access(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P39CO")
    co_email = "p39.coadvisor@example.com"
    co_teacher_id = _add_co_advisor(database, thesis_id=world.thesis_id, email=co_email)
    version = prepare_review_ready(
        app,
        world,
        database,
        notice="P39 co-advisor notice",
    )
    version_id = version["id"]
    submission_id = version["submission_id"]

    with logged_in_client(app, co_email, PASSWORD) as co_advisor:
        metadata = co_advisor.get(f"/api/v1/attempts/{world.attempt_id}/submission")
        assert metadata.status_code == 200, metadata.text
        versions = co_advisor.get(f"/api/v1/submissions/{submission_id}/versions")
        assert versions.status_code == 200, versions.text
        assert versions.json()["total"] == 1
        detail = co_advisor.get(f"/api/v1/submission-versions/{version_id}")
        assert detail.status_code == 200, detail.text
        assert detail.json()["files"][0]["file_kind"] == "MANUSCRIPT"
        download = co_advisor.get(f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT")
        assert download.status_code == 200, download.text
        assert download.content == PDF_BYTES
        review = co_advisor.get(f"/api/v1/submission-versions/{version_id}/review")
        assert review.status_code == 403, review.text
        assert (
            co_advisor.post(
                f"/api/v1/submission-versions/{version_id}/checks",
                headers=csrf(co_advisor),
                json={"check_type": "PLAGIARISM", "outcome": "NO_ISSUE"},
            ).status_code
            == 403
        )
        assert (
            co_advisor.put(
                f"/api/v1/submission-versions/{version_id}/private-notice",
                headers=csrf(co_advisor),
                json={"content": "Co-advisor must not edit the notice."},
            ).status_code
            == 403
        )
        assert (
            co_advisor.post(
                f"/api/v1/submission-versions/{version_id}/approve",
                headers=csrf(co_advisor),
                json={"expected_attempt_version": attempt_version(database, world.attempt_id)},
            ).status_code
            == 403
        )
        queue = co_advisor.get("/api/v1/approver/submissions")
        assert queue.status_code == 200
        assert queue.json()["total"] == 0
        before_approval = co_advisor.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert before_approval.status_code == 404, before_approval.text
        assert before_approval.json()["code"] == "SUBMISSION_DOSSIER_NOT_AVAILABLE"

    approve_normally(app, database, world, version_id)

    with logged_in_client(app, co_email, PASSWORD) as co_advisor:
        locked = co_advisor.get(f"/api/v1/attempts/{world.attempt_id}/submission")
        assert locked.status_code == 200, locked.text
        assert locked.json()["status"] == "LOCKED"
        assert co_advisor.get(f"/api/v1/submission-versions/{version_id}").status_code == 200
        approved_download = co_advisor.get(
            f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT"
        )
        assert approved_download.status_code == 200, approved_download.text
        assert approved_download.content == PDF_BYTES
        dossier = co_advisor.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert dossier.status_code == 403, dossier.text
        assert (
            co_advisor.get(
                f"/api/v1/attempts/{world.attempt_id}/dossier/files/MANUSCRIPT"
            ).status_code
            == 403
        )
        access_log = co_advisor.get(f"/api/v1/submission-versions/{version_id}/access-log")
        assert access_log.status_code == 403, access_log.text

    other_email = "p39.otherteacher@example.com"
    create_account(database, email=other_email, password=PASSWORD, roles=(Role.TEACHER,))
    with logged_in_client(app, other_email, PASSWORD) as other_teacher:
        assert (
            other_teacher.get(f"/api/v1/attempts/{world.attempt_id}/submission").status_code == 403
        )
        assert (
            other_teacher.get(
                f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT"
            ).status_code
            == 403
        )

    with database.read_session() as session:
        logs = list(
            session.scalars(
                select(SubmissionAccessLog)
                .where(
                    SubmissionAccessLog.submission_version_id == version_id,
                    SubmissionAccessLog.access_kind == SubmissionAccessKind.FILE_DOWNLOAD.value,
                )
                .order_by(SubmissionAccessLog.occurred_at, SubmissionAccessLog.id)
            ).all()
        )
        assert len(logs) == 2
        assert [row.role_scope for row in logs] == [
            SubmissionAccessRoleScope.CO_ADVISOR.value,
            SubmissionAccessRoleScope.CO_ADVISOR.value,
        ]
        assert all(row.access_grant_id is None for row in logs)
        assert all(row.file_object_id is not None for row in logs)
        assert all(row.version_status == "ACTIVE" for row in logs)
        assert all(row.actor_user_id is not None for row in logs)
        assert co_teacher_id


def test_co_advisor_can_read_prior_versions_and_auxiliary_files(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P39CV")
    co_email = "p39.coadvisorversions@example.com"
    _add_co_advisor(database, thesis_id=world.thesis_id, email=co_email)

    with logged_in_client(app, world.student_email, world.student_password) as student:
        first = upload_version(
            student,
            world.attempt_id,
            manuscript=("first.pdf", PDF_BYTES, "application/pdf"),
            auxiliary=("first-annex.zip", ZIP_BYTES, "application/zip"),
            idempotency_key="p39-co-first",
        )
        assert first.status_code == 201, first.text
        first_version = first.json()["version"]
        second = upload_version(
            student,
            world.attempt_id,
            manuscript=("second.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            auxiliary=("second-annex.zip", ZIP_BYTES, "application/zip"),
            expected_active_version_id=first_version["id"],
            idempotency_key="p39-co-second",
        )
        assert second.status_code == 201, second.text
        second_version = second.json()["version"]

    with logged_in_client(app, co_email, PASSWORD) as co_advisor:
        metadata = co_advisor.get(f"/api/v1/attempts/{world.attempt_id}/submission")
        assert metadata.status_code == 200, metadata.text
        assert metadata.json()["active_version"]["id"] == second_version["id"]
        versions = co_advisor.get(f"/api/v1/submissions/{second_version['submission_id']}/versions")
        assert versions.status_code == 200, versions.text
        assert versions.json()["total"] == 2
        assert {item["id"] for item in versions.json()["items"]} == {
            first_version["id"],
            second_version["id"],
        }
        for version in (first_version, second_version):
            detail = co_advisor.get(f"/api/v1/submission-versions/{version['id']}")
            assert detail.status_code == 200, detail.text
            assert {item["file_kind"] for item in detail.json()["files"]} == {
                "MANUSCRIPT",
                "AUXILIARY",
            }
        assert (
            co_advisor.get(
                f"/api/v1/submission-versions/{first_version['id']}/files/MANUSCRIPT"
            ).content
            == PDF_BYTES
        )
        assert (
            co_advisor.get(
                f"/api/v1/submission-versions/{first_version['id']}/files/AUXILIARY"
            ).content
            == ZIP_BYTES
        )
        assert (
            co_advisor.get(
                f"/api/v1/submission-versions/{second_version['id']}/files/MANUSCRIPT"
            ).content
            == PDF_BYTES_REPLACEMENT
        )
        assert (
            co_advisor.get(
                f"/api/v1/submission-versions/{second_version['id']}/files/AUXILIARY"
            ).content
            == ZIP_BYTES
        )

    with database.read_session() as session:
        logs = list(
            session.scalars(
                select(SubmissionAccessLog)
                .where(
                    SubmissionAccessLog.submission_version_id.in_(
                        [first_version["id"], second_version["id"]]
                    )
                )
                .order_by(SubmissionAccessLog.occurred_at, SubmissionAccessLog.id)
            ).all()
        )
        assert len(logs) == 4
        assert {row.role_scope for row in logs} == {SubmissionAccessRoleScope.CO_ADVISOR.value}
        assert [row.version_status for row in logs] == [
            "SUPERSEDED",
            "SUPERSEDED",
            "ACTIVE",
            "ACTIVE",
        ]
        assert all(row.access_grant_id is None for row in logs)
        assert all(row.file_object_id is not None for row in logs)


def test_vicedean_and_degree_coordinator_dossier_oversight_by_scope(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P39OV")
    committee_teachers = make_committee_teachers(database, "p39ov")
    add_committee(
        database,
        attempt_id=world.attempt_id,
        term_id=world.submission.world.term1_id,
        call_id=world.ordinary_call_id,
        members=[
            (item["teacher_id"], CommitteeMemberRole(item["role"])) for item in committee_teachers
        ],
    )
    version = prepare_review_ready(
        app,
        world,
        database,
        notice="P39 oversight notice",
    )
    version_id = version["id"]

    vice_email = "p39.vice@example.com"
    coordinator_email = "p39.coordinator@example.com"
    other_coordinator_email = "p39.othercoordinator@example.com"
    create_account(database, email=vice_email, password=PASSWORD, roles=(Role.VICEDEAN,))
    create_account(
        database,
        email=coordinator_email,
        password=PASSWORD,
        roles=(Role.TEACHER, Role.DEGREE_COORDINATOR),
    )
    create_account(
        database,
        email=other_coordinator_email,
        password=PASSWORD,
        roles=(Role.TEACHER, Role.DEGREE_COORDINATOR),
    )
    set_role_scopes(
        database,
        email=coordinator_email,
        role=Role.DEGREE_COORDINATOR,
        degree_ids=(world.degree_id,),
    )
    with database.write_session() as session:
        other_degree = Degree(
            code="P39-OTHER",
            name="Other degree",
            level="UNDERGRADUATE",
            kind="SINGLE",
            tfe_credits=12,
            status="ACTIVE",
        )
        session.add(other_degree)
        session.flush()
        other_degree_id = other_degree.id
    set_role_scopes(
        database,
        email=other_coordinator_email,
        role=Role.DEGREE_COORDINATOR,
        degree_ids=(other_degree_id,),
    )

    for email in (vice_email, coordinator_email):
        with logged_in_client(app, email, PASSWORD) as client:
            before = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
            assert before.status_code == 404, (email, before.text)
            assert before.json()["code"] == "SUBMISSION_DOSSIER_NOT_AVAILABLE"

    approve_normally(app, database, world, version_id)

    with logged_in_client(app, vice_email, PASSWORD) as vice:
        dossier = vice.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert dossier.status_code == 200, dossier.text
        assert dossier.json()["private_notice"]["content"] == "P39 oversight notice"
        download = vice.get(f"/api/v1/attempts/{world.attempt_id}/dossier/files/MANUSCRIPT")
        assert download.status_code == 200, download.text
        assert download.content == PDF_BYTES
        raw_download = vice.get(f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT")
        assert raw_download.status_code == 403, raw_download.text
        log_response = vice.get(
            f"/api/v1/submission-versions/{version_id}/access-log",
            params={"role_scope": "vicdean_oversight"},
        )
        assert log_response.status_code == 200, log_response.text
        assert log_response.json()["total"] == 2
        assert {item["role_scope"] for item in log_response.json()["items"]} == {
            "vicdean_oversight"
        }

    with logged_in_client(app, coordinator_email, PASSWORD) as coordinator:
        dossier = coordinator.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert dossier.status_code == 200, dossier.text
        download = coordinator.get(f"/api/v1/attempts/{world.attempt_id}/dossier/files/MANUSCRIPT")
        assert download.status_code == 200, download.text
        assert (
            coordinator.get(
                f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT"
            ).status_code
            == 403
        )

    with logged_in_client(app, other_coordinator_email, PASSWORD) as other_coordinator:
        assert (
            other_coordinator.get(f"/api/v1/attempts/{world.attempt_id}/dossier").status_code == 403
        )
        assert (
            other_coordinator.get(
                f"/api/v1/attempts/{world.attempt_id}/dossier/files/MANUSCRIPT"
            ).status_code
            == 403
        )

    with database.read_session() as session:
        logs = list(
            session.scalars(
                select(SubmissionAccessLog)
                .where(SubmissionAccessLog.submission_version_id == version_id)
                .order_by(SubmissionAccessLog.occurred_at, SubmissionAccessLog.id)
            ).all()
        )
        by_scope: dict[str, list[SubmissionAccessLog]] = {}
        for row in logs:
            by_scope.setdefault(row.role_scope, []).append(row)
        assert [row.access_kind for row in by_scope["vicdean_oversight"]] == [
            SubmissionAccessKind.DOSSIER_VIEW.value,
            SubmissionAccessKind.DOSSIER_FILE_DOWNLOAD.value,
        ]
        assert [row.access_kind for row in by_scope["degree_coordinator_oversight"]] == [
            SubmissionAccessKind.DOSSIER_VIEW.value,
            SubmissionAccessKind.DOSSIER_FILE_DOWNLOAD.value,
        ]
        assert all(row.access_grant_id is None for row in logs)
        assert "current_committee" not in by_scope
