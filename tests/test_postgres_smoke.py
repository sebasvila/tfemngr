"""PostgreSQL migration, Phase 3 flow, and concurrency smoke tests."""

from __future__ import annotations

import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, select, text

from backend.cli.fixtures.files import synthetic_auxiliary_zip, synthetic_pdf
from backend.config import Settings
from backend.main import create_app
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.models import User
from backend.modules.identity.roles import Role, permissions_for_roles
from backend.modules.notifications.models import OutboxEvent
from backend.modules.notifications.reminders import ReminderWorker
from backend.modules.people.models import Person
from backend.modules.submissions.models import FileObject, SubmissionVersion
from backend.platform.db import Database
from backend.platform.errors import ProblemException
from backend.platform.schema import ALEMBIC_INI, head_revision
from backend.shared.domain import CommitteeMemberRole, DegreeLevel
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD as P31_PASSWORD
from tests.p32_support import (
    create_submission_world,
    csrf,
    logged_in_client,
    upload_version,
)
from tests.p33_support import (
    active_scheme,
    approval_payload,
    attempt_version,
    create_review_world,
    full_scores,
    make_clerk_admin,
    scheme_dimensions_for,
    set_deadline,
)
from tests.p34_support import add_committee, make_committee_teachers
from tests.support import complete_mfa, create_account

POSTGRES_URL = os.environ.get("TFEM_TEST_POSTGRES_URL")
pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="TFEM_TEST_POSTGRES_URL is not configured",
)
PASSWORD = "Postgres-Smoke-2026!Aa"


def _migrate(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")


def _postgres_settings(database_url: str, tmp_path) -> Settings:
    return Settings(
        environment="test",
        log_level="WARNING",
        database_url=database_url,
        runtime_dir=str(tmp_path / "runtime"),
        files_root=str(tmp_path / "files"),
        secret_key=SecretStr("postgres-smoke-test-secret"),
        web_origins="http://localhost:5173",
    )


def test_postgres_migrations_and_authenticated_api_flow(tmp_path) -> None:
    assert POSTGRES_URL is not None
    suffix = uuid4().hex[:8]
    email = f"pg-{suffix}@example.com"
    database = Database(POSTGRES_URL)
    try:
        _migrate(POSTGRES_URL)
        with database.read_engine.connect() as connection:
            assert (
                connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                == head_revision()
            )
        create_account(
            database,
            email=email,
            password=PASSWORD,
            roles=(Role.CLERK_ADMIN,),
        )
        settings = _postgres_settings(POSTGRES_URL, tmp_path)
        with TestClient(create_app(settings)) as client:
            login = client.post(
                "/api/v1/auth/login",
                json={"login_id": email.split("@", 1)[0], "password": PASSWORD},
            )
            assert login.status_code == 200, login.text
            if login.json().get("next_step") == "MFA_SETUP":
                complete_mfa(client)
            headers = {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}

            degree = client.post(
                "/api/v1/degrees",
                headers=headers,
                json={
                    "code": f"PG-{suffix}",
                    "name": f"PostgreSQL degree {suffix}",
                    "level": "UNDERGRADUATE",
                    "tfe_credits": 12,
                },
            )
            assert degree.status_code == 201, degree.text
            assert client.get("/health/ready").status_code == 200
            assert client.get("/api/v1/admin/settings").status_code == 200
    finally:
        database.dispose()


class _FakeUpload:
    def __init__(self, filename: str, data: bytes, content_type: str) -> None:
        self.filename = filename
        self.content_type = content_type
        self._data = data
        self._offset = 0
        self.closed = False

    async def read(self, size: int = -1) -> bytes:
        if self._offset >= len(self._data):
            return b""
        end = len(self._data) if size < 0 else self._offset + size
        chunk = self._data[self._offset : end]
        self._offset = end
        return chunk

    async def close(self) -> None:
        self.closed = True


def _student_actor(database: Database, email: str) -> Actor:
    with database.read_session() as session:
        user = session.scalar(
            select(User).join(Person, Person.id == User.person_id).where(Person.email == email)
        )
        assert user is not None
        session.add(user)
        snapshot = SimpleNamespace(id=user.id, person_id=user.person_id)
    roles = frozenset({Role.STUDENT})
    return Actor(
        user=snapshot,  # type: ignore[arg-type]
        session=SimpleNamespace(),  # type: ignore[arg-type]
        roles=roles,
        permissions=permissions_for_roles(roles),
    )


def _direct_upload(
    service,
    actor: Actor,
    attempt_id: str,
    *,
    content: bytes,
    filename: str = "manuscript.pdf",
    expected_active_version_id: str | None = None,
    key: str,
):
    async def run():
        upload = _FakeUpload(filename, content, "application/pdf")
        try:
            return await service.upload_submission(
                actor,
                attempt_id,
                file_parts=[("manuscript", upload)],
                expected_active_version_id=expected_active_version_id,
                idempotency_key=key,
                context=RequestContext(request_id=f"pg-{key}"),
            )
        finally:
            await upload.close()

    try:
        return ("ok", asyncio.run(run()))
    except ProblemException as exc:
        return ("error", exc.status_code, exc.code.value)


def _parallel_upload(service, actions):
    barrier = Barrier(2)
    original_precheck = service._precheck_upload

    def wrapped_precheck(*args, **kwargs):
        result = original_precheck(*args, **kwargs)
        barrier.wait(timeout=20)
        return result

    service._precheck_upload = wrapped_precheck  # type: ignore[method-assign]

    def worker(action):
        return action()

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            return list(executor.map(worker, actions))
    finally:
        del service._precheck_upload


def test_postgres_phase3_flow_concurrency_and_reminders(tmp_path) -> None:
    assert POSTGRES_URL is not None
    suffix = uuid4().hex[:8]
    database = Database(POSTGRES_URL)
    try:
        _migrate(POSTGRES_URL)
        settings = _postgres_settings(POSTGRES_URL, tmp_path)
        app = create_app(settings)
        # Concurrent active-version winner/loser on PostgreSQL.
        conc = create_submission_world(database, prefix=f"PGC{suffix}")
        service = app.state.submission_service
        actor = _student_actor(database, conc.student_email)
        pdf = synthetic_pdf(f"PG-{suffix}-CONC")
        responses = _parallel_upload(
            service,
            [
                lambda: _direct_upload(
                    service,
                    actor,
                    conc.attempt_id,
                    content=pdf.content,
                    key=f"pg-{suffix}-a",
                ),
                lambda: _direct_upload(
                    service,
                    actor,
                    conc.attempt_id,
                    content=pdf.content,
                    key=f"pg-{suffix}-b",
                ),
            ],
        )
        assert sorted(item[0] for item in responses) == ["error", "ok"]
        assert [item[1:] for item in responses if item[0] == "error"] == [(409, "STALE_VERSION")]
        with database.read_session() as session:
            from backend.modules.submissions.models import Submission

            submission = session.scalar(
                select(Submission).where(Submission.attempt_id == conc.attempt_id)
            )
            assert submission is not None
            versions = list(
                session.scalars(
                    select(SubmissionVersion).where(
                        SubmissionVersion.submission_id == submission.id
                    )
                ).all()
            )
            assert len(versions) == 1
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(FileObject)
                    .where(FileObject.submission_version_id == versions[0].id)
                )
                == 1
            )

        # Concurrent idempotent replay/dedupe for the same key and content.
        retry = create_submission_world(database, prefix=f"PGR{suffix}")
        retry_actor = _student_actor(database, retry.student_email)
        retry_pdf = synthetic_pdf(f"PG-{suffix}-RETRY")
        retry_responses = _parallel_upload(
            service,
            [
                lambda: _direct_upload(
                    service,
                    retry_actor,
                    retry.attempt_id,
                    content=retry_pdf.content,
                    key=f"pg-{suffix}-same",
                ),
                lambda: _direct_upload(
                    service,
                    retry_actor,
                    retry.attempt_id,
                    content=retry_pdf.content,
                    key=f"pg-{suffix}-same",
                ),
            ],
        )
        retry_ok = [item for item in retry_responses if item[0] == "ok"]
        retry_errors = [item for item in retry_responses if item[0] == "error"]
        assert len(retry_ok) >= 1, retry_responses
        assert all(item[1] in {409} for item in retry_errors), retry_responses
        assert all(
            item[2] in {"STALE_VERSION", "IDEMPOTENCY_KEY_CONFLICT"} for item in retry_errors
        )
        retry_version_ids = {item[1].version.id for item in retry_ok}
        assert len(retry_version_ids) == 1
        final_retry = _direct_upload(
            service,
            retry_actor,
            retry.attempt_id,
            content=retry_pdf.content,
            key=f"pg-{suffix}-same",
        )
        assert final_retry[0] == "ok", final_retry
        assert final_retry[1].replayed is True
        assert final_retry[1].version.id in retry_version_ids
        with database.read_session() as session:
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(SubmissionVersion)
                    .where(SubmissionVersion.upload_idempotency_key == f"pg-{suffix}-same")
                )
                == 1
            )

        # Phase 3 upload, review, approval, dossier, access-log, and reminder flow.
        world = create_review_world(database, prefix=f"PGF{suffix}")
        committee_teachers = make_committee_teachers(database, f"PGF{suffix}")
        add_committee(
            database,
            attempt_id=world.attempt_id,
            term_id=world.submission.world.term1_id,
            call_id=world.ordinary_call_id,
            members=[
                (item["teacher_id"], CommitteeMemberRole(item["role"]))
                for item in committee_teachers
            ],
        )
        manuscript = synthetic_pdf(f"PG-{suffix}-V1")
        auxiliary = synthetic_auxiliary_zip(f"PG-{suffix}-AUX")
        with logged_in_client(
            app,
            world.student_email,
            world.student_password,
        ) as student:
            first = upload_version(
                student,
                world.attempt_id,
                manuscript=(manuscript.filename, manuscript.content, manuscript.media_type),
                auxiliary=(auxiliary.filename, auxiliary.content, auxiliary.media_type),
                idempotency_key=f"pg-{suffix}-v1",
            )
            assert first.status_code == 201, first.text
            version_id = first.json()["version"]["id"]
            replay = upload_version(
                student,
                world.attempt_id,
                manuscript=(manuscript.filename, manuscript.content, manuscript.media_type),
                auxiliary=(auxiliary.filename, auxiliary.content, auxiliary.media_type),
                idempotency_key=f"pg-{suffix}-v1",
            )
            assert replay.status_code == 200, replay.text
            assert replay.json()["replayed"] is True
            assert replay.json()["version"]["id"] == version_id
            dedupe = upload_version(
                student,
                world.attempt_id,
                manuscript=("renamed.pdf", manuscript.content, manuscript.media_type),
                auxiliary=(auxiliary.filename, auxiliary.content, auxiliary.media_type),
                expected_active_version_id=version_id,
                idempotency_key=f"pg-{suffix}-dedupe",
            )
            assert dedupe.status_code == 200, dedupe.text
            assert dedupe.json()["replayed"] is True
            assert dedupe.json()["version"]["id"] == version_id

        now = utc_now().replace(microsecond=0)
        deadline = now + timedelta(days=1)
        set_deadline(database, world.ordinary_call_id, deadline)
        reminder_worker = ReminderWorker(database)
        first_reminder = reminder_worker.process_once(now=now)
        assert first_reminder.approver_enqueued == 1
        second_reminder = reminder_worker.process_once(now=now)
        assert second_reminder.approver_enqueued == 0
        with database.read_session() as session:
            events = list(
                session.scalars(
                    select(OutboxEvent).where(
                        OutboxEvent.dedupe_key
                        == f"submission-review-reminder:{version_id}:{deadline.isoformat()}"
                    )
                ).all()
            )
            assert len(events) == 1

        scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
        dimensions = scheme_dimensions_for(database, scheme.id)
        with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
            review = teacher.get(f"/api/v1/submission-versions/{version_id}/review")
            assert review.status_code == 200, review.text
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
            draft = teacher.put(
                f"/api/v1/submission-versions/{version_id}/evaluation",
                headers=csrf(teacher),
                json={"scores": full_scores(dimensions, score="8.50")},
            )
            assert draft.status_code == 200, draft.text
            submitted = teacher.post(
                f"/api/v1/submission-versions/{version_id}/evaluation/submit",
                headers=csrf(teacher),
                json={"expected_version": draft.json()["version"]},
            )
            assert submitted.status_code == 200, submitted.text
            notice = teacher.put(
                f"/api/v1/submission-versions/{version_id}/private-notice",
                headers=csrf(teacher),
                json={"content": f"PG private notice {suffix}"},
            )
            assert notice.status_code == 200, notice.text
            approved = teacher.post(
                f"/api/v1/submission-versions/{version_id}/approve",
                headers=csrf(teacher),
                json=approval_payload(attempt_version(database, world.attempt_id)),
            )
            assert approved.status_code == 200, approved.text
            assert approved.json()["attempt_status"] == "APPROVED_FOR_DEFENCE"

        member = committee_teachers[0]
        with logged_in_client(app, member["email"], member["password"]) as committee_member:
            dossier = committee_member.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
            assert dossier.status_code == 200, dossier.text
            assert dossier.json()["private_notice"]["content"] == f"PG private notice {suffix}"
            download = committee_member.get(
                f"/api/v1/attempts/{world.attempt_id}/dossier/files/MANUSCRIPT"
            )
            assert download.status_code == 200, download.text
            assert download.content == manuscript.content

        clerk_email = f"pgflow-{suffix}@example.com"
        make_clerk_admin(database, email=clerk_email)
        with logged_in_client(app, clerk_email, P31_PASSWORD) as clerk:
            access_log = clerk.get(f"/api/v1/submission-versions/{version_id}/access-log")
            assert access_log.status_code == 200, access_log.text
            kinds = {item["access_kind"] for item in access_log.json()["items"]}
            assert {"REVIEW_VIEW", "DOSSIER_VIEW", "DOSSIER_FILE_DOWNLOAD"} <= kinds
    finally:
        database.dispose()
