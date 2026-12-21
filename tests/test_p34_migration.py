"""P3.4 populated migration backfill and downgrade/upgrade tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, select, text
from sqlalchemy.exc import DatabaseError

from backend.config import Settings
from backend.main import create_app
from backend.modules.audit.models import AuditEvent
from backend.modules.committees.models import Committee, CommitteeMember
from backend.modules.dossier.models import SubmissionAccessGrant, SubmissionAccessLog
from backend.modules.notifications.models import OutboxEvent
from backend.modules.submissions.models import Submission, SubmissionVersion
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI
from backend.shared.domain import CommitteeMemberRole
from tests.p33_support import create_review_world, prepare_review_ready
from tests.p34_support import add_committee, approve_normally, make_committee_teachers


def _config(url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", url)
    return config


def _count(database: Database, model, *criteria) -> int:
    with database.read_session() as session:
        statement = select(func.count()).select_from(model)
        if criteria:
            statement = statement.where(*criteria)
        return int(session.scalar(statement) or 0)


def test_populated_p33_database_backfills_grants_and_downgrade_preserves_data(
    database_url: str,
    tmp_path: Path,
) -> None:
    config = _config(database_url)
    command.upgrade(config, "head")
    settings = Settings(
        environment="test",
        log_level="WARNING",
        database_url=database_url,
        runtime_dir=str(tmp_path / "runtime"),
        files_root=str(tmp_path / "files"),
        secret_key=SecretStr("test-only-secret"),
        web_origins="http://localhost:5173",
    )
    app: FastAPI = create_app(settings)
    database = Database(database_url)
    try:
        world = create_review_world(database, prefix="P34M1")
        committee_teachers = make_committee_teachers(database, "p34m1")
        committee_id = add_committee(
            database,
            attempt_id=world.attempt_id,
            term_id=world.submission.world.term1_id,
            call_id=world.ordinary_call_id,
            members=[
                (item["teacher_id"], CommitteeMemberRole(item["role"]))
                for item in committee_teachers
            ],
        )
        version = prepare_review_ready(app, world, database)
        version_id = version["id"]
        approve_normally(app, database, world, version_id)

        # A second approved attempt with no active committee must get no fabricated grant.
        bare_world = create_review_world(database, prefix="P34M2")
        bare_version = prepare_review_ready(app, bare_world, database)
        bare_version_id = bare_version["id"]
        approve_normally(app, database, bare_world, bare_version_id)

        with database.read_session() as session:
            submission = session.scalar(
                select(Submission).where(Submission.attempt_id == world.attempt_id)
            )
            stored_version = session.get(SubmissionVersion, version_id)
            assert submission is not None and stored_version is not None
            locked_by = submission.locked_by_user_id
            approved_at = stored_version.approved_at
            assert locked_by is not None and approved_at is not None
            counts = {
                "audit": int(session.scalar(select(func.count()).select_from(AuditEvent)) or 0),
                "outbox": int(session.scalar(select(func.count()).select_from(OutboxEvent)) or 0),
                "submission": int(
                    session.scalar(select(func.count()).select_from(Submission)) or 0
                ),
                "version": int(
                    session.scalar(select(func.count()).select_from(SubmissionVersion)) or 0
                ),
                "committee": int(session.scalar(select(func.count()).select_from(Committee)) or 0),
                "member": int(
                    session.scalar(select(func.count()).select_from(CommitteeMember)) or 0
                ),
            }
    finally:
        database.dispose()
        with TestClient(app):
            pass

    command.downgrade(config, "0042_checks_advisor_evaluation")
    check_db = Database(database_url)
    try:
        with check_db.read_session() as session:
            tables = set(
                session.execute(
                    text("SELECT name FROM sqlite_master WHERE type = 'table'")
                ).scalars()
            )
            assert "submission_access_grant" not in tables
            assert "submission_access_log" not in tables
            assert _count(check_db, OutboxEvent) == counts["outbox"]
            assert _count(check_db, AuditEvent) == counts["audit"]
            assert _count(check_db, Submission) == counts["submission"]
            assert _count(check_db, SubmissionVersion) == counts["version"]
            assert _count(check_db, Committee) == counts["committee"]
            assert _count(check_db, CommitteeMember) == counts["member"]
    finally:
        check_db.dispose()

    command.upgrade(config, "head")
    verify_db = Database(database_url)
    try:
        with verify_db.read_session() as session:
            grants = list(
                session.scalars(
                    select(SubmissionAccessGrant).where(
                        SubmissionAccessGrant.submission_version_id == version_id
                    )
                ).all()
            )
            assert len(grants) == 3
            assert {grant.source_committee_id for grant in grants} == {committee_id}
            assert {grant.teacher_id for grant in grants} == {
                item["teacher_id"] for item in committee_teachers
            }
            assert all(grant.revoked_at is None for grant in grants)
            assert all(grant.granted_by_user_id == locked_by for grant in grants)
            assert {grant.granted_at for grant in grants} == {approved_at}
            assert (
                int(
                    session.scalar(
                        select(func.count())
                        .select_from(SubmissionAccessGrant)
                        .where(SubmissionAccessGrant.submission_version_id == bare_version_id)
                    )
                    or 0
                )
                == 0
            )
            assert _count(verify_db, AuditEvent) == counts["audit"]
            assert _count(verify_db, OutboxEvent) == counts["outbox"]
            assert session.get(SubmissionVersion, version_id) is not None
            assert (
                int(
                    session.scalar(
                        select(func.count())
                        .select_from(CommitteeMember)
                        .where(CommitteeMember.committee_id == committee_id)
                    )
                    or 0
                )
                == 3
            )
            assert (
                int(session.scalar(select(func.count()).select_from(SubmissionAccessLog)) or 0) == 0
            )
    finally:
        verify_db.dispose()

    # Append-only triggers survive downgrade/upgrade.
    with verify_db.write_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO submission_access_log "
                "(id, occurred_at, actor_user_id, attempt_id, submission_id, "
                "submission_version_id, file_object_id, access_grant_id, access_kind, "
                "role_scope, version_status, request_id, ip_address) "
                "SELECT 'log-1', CURRENT_TIMESTAMP, NULL, s.attempt_id, s.id, "
                "v.id, NULL, NULL, 'REVIEW_VIEW', 'current_approver', 'ACTIVE', NULL, NULL "
                "FROM submission_version v JOIN submission s ON s.id = v.submission_id "
                "WHERE v.id = :version_id"
            ),
            {"version_id": version_id},
        )
    with pytest.raises(DatabaseError), verify_db.write_engine.begin() as connection:
        connection.execute(
            text("UPDATE submission_access_log SET ip_address = '192.0.2.1' WHERE id = 'log-1'")
        )
    with pytest.raises(DatabaseError), verify_db.write_engine.begin() as connection:
        connection.execute(text("DELETE FROM submission_access_log WHERE id = 'log-1'"))
    with verify_db.read_session() as session:
        assert session.get(SubmissionAccessLog, "log-1") is not None

    # Oversight dossier rows carry no grant; committee dossier rows still require one.
    with verify_db.write_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO submission_access_log "
                "(id, occurred_at, actor_user_id, attempt_id, submission_id, "
                "submission_version_id, file_object_id, access_grant_id, access_kind, "
                "role_scope, version_status, request_id, ip_address) "
                "SELECT 'log-2', CURRENT_TIMESTAMP, NULL, s.attempt_id, s.id, "
                "v.id, NULL, NULL, 'DOSSIER_VIEW', 'vicdean_oversight', 'ACTIVE', NULL, NULL "
                "FROM submission_version v JOIN submission s ON s.id = v.submission_id "
                "WHERE v.id = :version_id"
            ),
            {"version_id": version_id},
        )
    with verify_db.read_session() as session:
        grant_id = session.scalar(
            select(SubmissionAccessGrant.id).where(
                SubmissionAccessGrant.submission_version_id == version_id
            )
        )
        assert grant_id is not None
    with pytest.raises(DatabaseError), verify_db.write_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO submission_access_log "
                "(id, occurred_at, actor_user_id, attempt_id, submission_id, "
                "submission_version_id, file_object_id, access_grant_id, access_kind, "
                "role_scope, version_status, request_id, ip_address) "
                "SELECT 'log-3', CURRENT_TIMESTAMP, NULL, s.attempt_id, s.id, "
                "v.id, NULL, NULL, 'DOSSIER_VIEW', 'current_committee', 'ACTIVE', NULL, NULL "
                "FROM submission_version v JOIN submission s ON s.id = v.submission_id "
                "WHERE v.id = :version_id"
            ),
            {"version_id": version_id},
        )
    with pytest.raises(DatabaseError), verify_db.write_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO submission_access_log "
                "(id, occurred_at, actor_user_id, attempt_id, submission_id, "
                "submission_version_id, file_object_id, access_grant_id, access_kind, "
                "role_scope, version_status, request_id, ip_address) "
                "SELECT 'log-4', CURRENT_TIMESTAMP, NULL, s.attempt_id, s.id, "
                "v.id, NULL, :grant_id, 'DOSSIER_VIEW', 'vicdean_oversight', "
                "'ACTIVE', NULL, NULL "
                "FROM submission_version v JOIN submission s ON s.id = v.submission_id "
                "WHERE v.id = :version_id"
            ),
            {"version_id": version_id, "grant_id": grant_id},
        )
