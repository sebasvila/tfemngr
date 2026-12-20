"""P3.2 submission upload, read, download, and lifecycle contract tests."""

from __future__ import annotations

import asyncio
import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from backend.modules.audit.models import AuditEvent
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.models import User
from backend.modules.identity.roles import Role, permissions_for_roles
from backend.modules.people.models import Person
from backend.modules.reference.models import DefenceCall
from backend.modules.submissions.lifecycle import (
    SubmissionLifecycleError,
    SubmissionLifecycleHook,
    lock_submission_for_approval,
)
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.modules.submissions.service import SubmissionService
from backend.modules.submissions.storage import (
    LocalContentAddressedStorage,
    StorageUnavailableError,
)
from backend.modules.submissions.validation import (
    FileInspectionError,
    FileInspectionPort,
    NoInspectionPort,
)
from backend.platform.db import Database
from backend.platform.errors import ProblemException
from backend.shared.domain import SubmissionFileKind, SubmissionStatus, ThesisAttemptStatus
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD
from tests.p32_support import (
    GZIP_BYTES,
    PDF_BYTES,
    PDF_BYTES_REPLACEMENT,
    ZIP_BYTES,
    create_submission_world,
    csrf,
    logged_in_client,
    upload_version,
)
from tests.support import create_account


class RecordingHook(SubmissionLifecycleHook):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None, str | None]] = []

    def on_version_uploaded(
        self,
        session,
        version,
        previous_version_id,
        actor_user_id,
        at,
    ) -> None:
        del session, at
        self.calls.append((version.id, previous_version_id, actor_user_id))


class RejectingInspection(FileInspectionPort):
    def inspect(self, context) -> None:
        del context
        raise FileInspectionError("Rejected by the inspection adapter.")


class FailingInspection(FileInspectionPort):
    def inspect(self, context) -> None:
        del context
        raise RuntimeError("inspection backend offline")


def _output_files(directory) -> list:
    from pathlib import Path

    root = Path(directory)
    return [path for path in root.rglob("*") if path.is_file()] if root.exists() else []


def test_first_upload_creates_active_version_and_reads(
    app: FastAPI,
    database: Database,
) -> None:
    sw = create_submission_world(database, prefix="P32A")
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        result = upload_version(
            student,
            sw.attempt_id,
            auxiliary=("notes.zip", ZIP_BYTES, "application/x-zip-compressed"),
            idempotency_key="key-1",
        )
        assert result.status_code == 201, result.text
        body = result.json()
        assert body["replayed"] is False
        version = body["version"]
        assert version["version_number"] == 1
        assert version["status"] == "ACTIVE"
        assert version["approved_at"] is None
        kinds = {item["file_kind"]: item for item in version["files"]}
        assert set(kinds) == {"MANUSCRIPT", "AUXILIARY"}
        assert kinds["MANUSCRIPT"]["original_filename"] == "manuscript.pdf"
        assert kinds["MANUSCRIPT"]["media_type"] == "application/pdf"
        assert kinds["MANUSCRIPT"]["sha256"] == hashlib.sha256(PDF_BYTES).hexdigest()
        assert kinds["AUXILIARY"]["media_type"] == "application/zip"
        submission_id = version["submission_id"]
        version_id = version["id"]
        manuscript_id = kinds["MANUSCRIPT"]["id"]
        assert "storage_key" not in result.text

        submission = student.get(f"/api/v1/attempts/{sw.attempt_id}/submission")
        assert submission.status_code == 200, submission.text
        sub_body = submission.json()
        assert sub_body["id"] == submission_id
        assert sub_body["status"] == "OPEN"
        assert sub_body["version_count"] == 1
        assert sub_body["active_version"]["id"] == version_id

        listing = student.get(f"/api/v1/submissions/{submission_id}/versions")
        assert listing.status_code == 200, listing.text
        assert listing.json()["total"] == 1
        assert listing.json()["items"][0]["id"] == version_id

        version_read = student.get(f"/api/v1/submission-versions/{version_id}")
        assert version_read.status_code == 200, version_read.text
        assert len(version_read.json()["files"]) == 2

        download = student.get(f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT")
        assert download.status_code == 200, download.text
        assert download.content == PDF_BYTES
        assert download.headers["content-type"] == "application/pdf"
        assert download.headers["content-length"] == str(len(PDF_BYTES))
        assert download.headers["content-disposition"].startswith("attachment;")
        assert download.headers["cache-control"] == "private, no-store"
        assert download.headers["x-content-type-options"] == "nosniff"

    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, sw.attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.UNDER_REVIEW.value
        assert attempt.submitted_at is not None
        submission = session.get(Submission, submission_id)
        assert submission is not None
        assert submission.status == "OPEN"
        assert submission.version == 1
        version = session.get(SubmissionVersion, version_id)
        assert version is not None
        assert version.upload_idempotency_key == "key-1"
        files = list(
            session.scalars(
                select(FileObject).where(FileObject.submission_version_id == version_id)
            ).all()
        )
        assert len(files) == 2
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "submission.version.uploaded",
                AuditEvent.entity_id == version_id,
            )
        )
        assert audit is not None
        download_audits = list(
            session.scalars(
                select(AuditEvent).where(
                    AuditEvent.action == "submission.file.downloaded",
                    AuditEvent.entity_id == manuscript_id,
                )
            ).all()
        )
        assert len(download_audits) == 1
        assert download_audits[0].after_json is not None
        assert '"role_scope": "student_owner"' in download_audits[0].after_json
        assert '"version_status": "ACTIVE"' in download_audits[0].after_json
        assert files[0].storage_key not in (audit.after_json or "")


def test_replacement_history_and_authorized_read_download_scopes(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _admin_headers, _ = superuser_client
    sw = create_submission_world(database, prefix="P32B", students=2)
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        first = upload_version(
            student,
            sw.attempt_id,
            auxiliary=("appendix.zip", ZIP_BYTES, "application/zip"),
            idempotency_key="key-1",
        )
        assert first.status_code == 201, first.text
        version1 = first.json()["version"]
        submission_id = version1["submission_id"]

        missing_expected = upload_version(
            student,
            sw.attempt_id,
            manuscript=("replacement.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            idempotency_key="key-2",
        )
        assert missing_expected.status_code == 422, missing_expected.text
        assert missing_expected.json()["code"] == "VALIDATION_ERROR"
        assert missing_expected.json()["errors"][0]["field"] == ("body.expected_active_version_id")

        stale = upload_version(
            student,
            sw.attempt_id,
            manuscript=("replacement.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            expected_active_version_id="wrong-version",
            idempotency_key="key-3",
        )
        assert stale.status_code == 409, stale.text
        assert stale.json()["code"] == "STALE_VERSION"

        second = upload_version(
            student,
            sw.attempt_id,
            manuscript=("replacement.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            expected_active_version_id=version1["id"],
            idempotency_key="key-4",
        )
        assert second.status_code == 201, second.text
        version2 = second.json()["version"]
        assert version2["version_number"] == 2
        assert version2["status"] == "ACTIVE"
        assert [item["file_kind"] for item in version2["files"]] == ["MANUSCRIPT"]

        history = student.get(f"/api/v1/submissions/{submission_id}/versions").json()
        assert history["total"] == 2
        assert [item["id"] for item in history["items"]] == [version2["id"], version1["id"]]
        assert history["items"][1]["status"] == "SUPERSEDED"
        assert history["items"][1]["superseded_at"] is not None
        assert (
            student.get(f"/api/v1/submission-versions/{version1['id']}/files/AUXILIARY").status_code
            == 200
        )
        assert (
            student.get(f"/api/v1/submission-versions/{version2['id']}/files/AUXILIARY").status_code
            == 404
        )
        assert (
            student.get(f"/api/v1/submission-versions/{version2['id']}/files/MANUSCRIPT").content
            == PDF_BYTES_REPLACEMENT
        )

    with database.read_session() as session:
        submission = session.get(Submission, submission_id)
        assert submission is not None
        assert submission.version == 2
        attempt = session.get(ThesisAttempt, sw.attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.UNDER_REVIEW.value
        old = session.get(SubmissionVersion, version1["id"])
        assert old is not None
        assert old.status == "SUPERSEDED"
        assert old.approved_at is None

    with logged_in_client(app, sw.teacher_email, sw.teacher_password) as teacher:
        assert teacher.get(f"/api/v1/submissions/{submission_id}").status_code == 200
        assert teacher.get(f"/api/v1/submissions/{submission_id}/versions").status_code == 200
        assert (
            teacher.get(f"/api/v1/submission-versions/{version1['id']}/files/MANUSCRIPT").content
            == PDF_BYTES
        )
        assert (
            teacher.get(f"/api/v1/submission-versions/{version2['id']}/files/MANUSCRIPT").content
            == PDF_BYTES_REPLACEMENT
        )
        assert (
            teacher.post(
                f"/api/v1/attempts/{sw.attempt_id}/submissions",
                files=[("manuscript", ("x.pdf", PDF_BYTES, "application/pdf"))],
                headers={**csrf(teacher), "Idempotency-Key": "teacher-key"},
            ).status_code
            == 403
        )

    with logged_in_client(
        app,
        sw.world.student_emails[1],
        PASSWORD,
    ) as other_student:
        assert other_student.get(f"/api/v1/submissions/{submission_id}").status_code == 403
        assert (
            other_student.get(
                f"/api/v1/submission-versions/{version2['id']}/files/MANUSCRIPT"
            ).status_code
            == 403
        )
        assert (
            upload_version(
                other_student,
                sw.attempt_id,
                idempotency_key="other-student-key",
            ).status_code
            == 403
        )

    create_account(
        database,
        email="p32b.other.teacher@example.com",
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )
    with logged_in_client(app, "p32b.other.teacher@example.com", PASSWORD) as other_teacher:
        assert other_teacher.get(f"/api/v1/submissions/{submission_id}").status_code == 403

    create_account(
        database,
        email="p32b.clerk@example.com",
        password=PASSWORD,
        roles=(Role.CLERK_PLAIN,),
    )
    with logged_in_client(app, "p32b.clerk@example.com", PASSWORD) as clerk:
        assert clerk.get(f"/api/v1/submissions/{submission_id}").status_code == 200
        assert clerk.get(f"/api/v1/submissions/{submission_id}/versions").status_code == 200
        assert (
            clerk.get(f"/api/v1/submission-versions/{version2['id']}/files/MANUSCRIPT").status_code
            == 403
        )

    assert admin.get(f"/api/v1/submissions/{submission_id}").status_code == 200
    assert (
        admin.get(f"/api/v1/submission-versions/{version2['id']}/files/MANUSCRIPT").status_code
        == 403
    )


def test_idempotency_replay_conflict_dedupe_and_hook(
    app: FastAPI,
    database: Database,
) -> None:
    sw = create_submission_world(database, prefix="P32C")
    hook = RecordingHook()
    app.state.submission_service.hook = hook
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        first = upload_version(student, sw.attempt_id, idempotency_key="key-1")
        assert first.status_code == 201, first.text
        version1 = first.json()["version"]
        replay = upload_version(student, sw.attempt_id, idempotency_key="key-1")
        assert replay.status_code == 200, replay.text
        assert replay.json()["replayed"] is True
        assert replay.json()["version"]["id"] == version1["id"]

        conflict = upload_version(
            student,
            sw.attempt_id,
            manuscript=("different.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            idempotency_key="key-1",
        )
        assert conflict.status_code == 409, conflict.text
        assert conflict.json()["code"] == "IDEMPOTENCY_KEY_CONFLICT"

        dedupe = upload_version(
            student,
            sw.attempt_id,
            manuscript=("renamed.pdf", PDF_BYTES, "application/pdf"),
            expected_active_version_id=version1["id"],
            idempotency_key="new-key-dedupe",
        )
        assert dedupe.status_code == 200, dedupe.text
        assert dedupe.json()["replayed"] is True
        assert dedupe.json()["version"]["id"] == version1["id"]

        version2_response = upload_version(
            student,
            sw.attempt_id,
            manuscript=("v2.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            expected_active_version_id=version1["id"],
            idempotency_key="key-2",
        )
        assert version2_response.status_code == 201, version2_response.text
        version2 = version2_response.json()["version"]

        superseded_replay = upload_version(
            student,
            sw.attempt_id,
            idempotency_key="key-1",
        )
        assert superseded_replay.status_code == 200, superseded_replay.text
        assert superseded_replay.json()["replayed"] is True
        assert superseded_replay.json()["version"]["id"] == version1["id"]
        assert superseded_replay.json()["version"]["status"] == "SUPERSEDED"

    assert [call[0] for call in hook.calls] == [version1["id"], version2["id"]]
    with database.read_session() as session:
        assert session.scalar(select(func.count()).select_from(SubmissionVersion)) == 2
        assert session.scalar(select(func.count()).select_from(FileObject)) == 2
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(AuditEvent.action == "submission.version.uploaded")
            )
            == 2
        )

    app.state.submission_service.hook = SubmissionLifecycleHook()
    sw2 = create_submission_world(database, prefix="P32D")
    with logged_in_client(app, sw2.student_email, sw2.student_password) as student:
        failed = upload_version(
            student,
            sw2.attempt_id,
            manuscript=("bad.pdf", b"not a pdf", "application/pdf"),
            idempotency_key="retry-key",
        )
        assert failed.status_code == 422, failed.text
        retried = upload_version(
            student,
            sw2.attempt_id,
            idempotency_key="retry-key",
        )
        assert retried.status_code == 201, retried.text


def test_validation_errors_and_filename_sanitization(
    app: FastAPI,
    database: Database,
) -> None:
    sw = create_submission_world(database, prefix="P32E")
    service = app.state.submission_service
    storage = service.storage
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        missing = upload_version(
            student,
            sw.attempt_id,
            manuscript=None,
            idempotency_key="err-1",
        )
        assert missing.status_code == 422
        assert missing.json()["code"] == "SUBMISSION_VALIDATION_FAILED"
        assert missing.json()["errors"][0]["field"] == "body.manuscript"
        assert missing.json()["errors"][0]["message"] == "A manuscript PDF is required."

        repeated_manuscript = upload_version(
            student,
            sw.attempt_id,
            idempotency_key="err-2",
            extra_files=[
                ("manuscript", ("second.pdf", PDF_BYTES, "application/pdf")),
            ],
        )
        assert repeated_manuscript.status_code == 422
        assert repeated_manuscript.json()["errors"][0]["message"] == (
            "Only one manuscript file is allowed."
        )

        repeated_aux = upload_version(
            student,
            sw.attempt_id,
            auxiliary=("a.zip", ZIP_BYTES, "application/zip"),
            idempotency_key="err-3",
            extra_files=[
                ("auxiliary", ("b.zip", ZIP_BYTES, "application/zip")),
            ],
        )
        assert repeated_aux.status_code == 422
        assert repeated_aux.json()["errors"][0]["message"] == (
            "Only one auxiliary file is allowed."
        )

        unexpected = upload_version(
            student,
            sw.attempt_id,
            idempotency_key="err-4",
            extra_files=[("other", ("x.pdf", PDF_BYTES, "application/pdf"))],
        )
        assert unexpected.status_code == 422
        assert unexpected.json()["errors"][0]["message"] == "Unexpected file part."

        no_key = upload_version(
            student,
            sw.attempt_id,
            idempotency_key=None,
        )
        assert no_key.status_code == 422
        assert no_key.json()["code"] == "VALIDATION_ERROR"
        assert no_key.json()["errors"][0]["field"] == "header.Idempotency-Key"

        bad_key = upload_version(
            student,
            sw.attempt_id,
            idempotency_key="bad key!",
        )
        assert bad_key.status_code == 422
        assert bad_key.json()["code"] == "VALIDATION_ERROR"

        empty = upload_version(
            student,
            sw.attempt_id,
            manuscript=("empty.pdf", b"", "application/pdf"),
            idempotency_key="err-5",
        )
        assert empty.status_code == 422
        assert empty.json()["errors"][0]["message"] == "The file is empty."

        bad_extension = upload_version(
            student,
            sw.attempt_id,
            manuscript=("manuscript.txt", PDF_BYTES, "application/pdf"),
            idempotency_key="err-6",
        )
        assert bad_extension.status_code == 415
        assert bad_extension.json()["code"] == "SUBMISSION_FILE_TYPE_NOT_ALLOWED"
        assert bad_extension.json()["errors"][0]["message"] == (
            "The file extension is not allowed."
        )

        bad_media = upload_version(
            student,
            sw.attempt_id,
            manuscript=("manuscript.pdf", PDF_BYTES, "text/plain"),
            idempotency_key="err-7",
        )
        assert bad_media.status_code == 415
        assert bad_media.json()["errors"][0]["message"] == "The file type is not allowed."

        bad_pdf = upload_version(
            student,
            sw.attempt_id,
            manuscript=("manuscript.pdf", b"plain bytes", "application/pdf"),
            idempotency_key="err-8",
        )
        assert bad_pdf.status_code == 422
        assert bad_pdf.json()["errors"][0]["message"] == ("The manuscript is not a valid PDF.")

        bad_zip = upload_version(
            student,
            sw.attempt_id,
            auxiliary=("notes.zip", GZIP_BYTES, "application/zip"),
            idempotency_key="err-9",
        )
        assert bad_zip.status_code == 422
        assert bad_zip.json()["errors"][0]["message"] == (
            "The file content does not match its declared type."
        )

        bad_gzip = upload_version(
            student,
            sw.attempt_id,
            auxiliary=("notes.tar.gz", ZIP_BYTES, "application/gzip"),
            idempotency_key="err-10",
        )
        assert bad_gzip.status_code == 422

        from backend.modules.submissions.validation import (
            FileValidationError,
            normalize_filename,
        )

        with pytest.raises(FileValidationError):
            normalize_filename("bad\x00name.pdf")
        with pytest.raises(FileValidationError):
            normalize_filename("x" * 260 + ".pdf")

        # No failed request leaves a submission, version, file, or temp file.
        with database.read_session() as session:
            assert session.scalar(select(func.count()).select_from(Submission)) == 0
        assert list(storage.iter_temp_files()) == []

        sanitized = upload_version(
            student,
            sw.attempt_id,
            manuscript=("..\\..\\nested/report.PDF", PDF_BYTES, "application/pdf"),
            auxiliary=("bundle.tar.gz", GZIP_BYTES, "application/x-gzip"),
            idempotency_key="valid-1",
        )
        assert sanitized.status_code == 201, sanitized.text
        files = {item["file_kind"]: item for item in sanitized.json()["version"]["files"]}
        assert files["MANUSCRIPT"]["original_filename"] == "report.PDF"
        assert files["AUXILIARY"]["media_type"] == "application/gzip"

        no_csrf = student.post(
            f"/api/v1/attempts/{sw.attempt_id}/submissions",
            files=[("manuscript", ("m.pdf", PDF_BYTES, "application/pdf"))],
            headers={"Idempotency-Key": "no-csrf"},
        )
        assert no_csrf.status_code == 403
        assert no_csrf.json()["code"] == "CSRF_INVALID"


def test_limits_inspection_cleanup_and_storage_failures(
    app: FastAPI,
    database: Database,
) -> None:
    sw = create_submission_world(database, prefix="P32F")
    service = app.state.submission_service
    storage = service.storage
    original_settings = service.settings
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        service.settings = original_settings.model_copy(
            update={"submission_manuscript_max_bytes": len(PDF_BYTES)}
        )
        at_limit = upload_version(student, sw.attempt_id, idempotency_key="limit-1")
        assert at_limit.status_code == 201, at_limit.text
        version1 = at_limit.json()["version"]

        too_large = upload_version(
            student,
            sw.attempt_id,
            manuscript=(
                "bigger.pdf",
                PDF_BYTES + b"extra",
                "application/pdf",
            ),
            expected_active_version_id=version1["id"],
            idempotency_key="limit-2",
        )
        assert too_large.status_code == 413, too_large.text
        assert too_large.json()["code"] == "SUBMISSION_FILE_TOO_LARGE"
        assert list(storage.iter_temp_files()) == []
        with database.read_session() as session:
            assert session.scalar(select(func.count()).select_from(SubmissionVersion)) == 1
            active = session.scalar(select(SubmissionVersion))
            assert active is not None
            assert active.id == version1["id"]
            assert active.status == "ACTIVE"
        service.settings = original_settings

        service.inspection = RejectingInspection()
        rejected = upload_version(
            student,
            sw.attempt_id,
            manuscript=("v2.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            expected_active_version_id=version1["id"],
            idempotency_key="inspect-1",
        )
        assert rejected.status_code == 422, rejected.text
        assert rejected.json()["code"] == "SUBMISSION_VALIDATION_FAILED"
        assert rejected.json()["errors"][0]["message"] == ("Rejected by the inspection adapter.")
        service.inspection = FailingInspection()
        inspection_failure = upload_version(
            student,
            sw.attempt_id,
            manuscript=("v2.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            expected_active_version_id=version1["id"],
            idempotency_key="inspect-2",
        )
        assert inspection_failure.status_code == 422, inspection_failure.text
        assert inspection_failure.json()["errors"][0]["message"] == (
            "The file could not be inspected."
        )
        service.inspection = NoInspectionPort()
        assert list(storage.iter_temp_files()) == []
        with database.read_session() as session:
            assert session.scalar(select(func.count()).select_from(SubmissionVersion)) == 1

        original_finalize = storage.finalize

        def fail_finalize(*args, **kwargs):
            raise OSError("disk full")

        storage.finalize = fail_finalize  # type: ignore[method-assign]
        failed = upload_version(
            student,
            sw.attempt_id,
            manuscript=("v2.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            expected_active_version_id=version1["id"],
            idempotency_key="storage-fail",
        )
        assert failed.status_code == 503, failed.text
        assert failed.json()["code"] == "SUBMISSION_STORAGE_UNAVAILABLE"
        storage.finalize = original_finalize  # type: ignore[method-assign]
        assert list(storage.iter_temp_files()) == []
        with database.read_session() as session:
            assert session.scalar(select(func.count()).select_from(SubmissionVersion)) == 1
            active = session.scalar(select(SubmissionVersion))
            assert active is not None
            assert active.id == version1["id"]
            assert active.status == "ACTIVE"


def test_deadline_status_lock_and_integrity_errors(
    app: FastAPI,
    database: Database,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sw = create_submission_world(database, prefix="P32G")
    service = app.state.submission_service
    fixed = utc_now().replace(microsecond=0)
    with database.write_session() as session:
        call = session.get(DefenceCall, sw.world.ordinary_call_id)
        assert call is not None
        call.submission_deadline = fixed
        session.flush()
    monkeypatch.setattr(service, "_now", lambda: fixed)
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        at_deadline = upload_version(student, sw.attempt_id, idempotency_key="deadline-1")
        assert at_deadline.status_code == 409, at_deadline.text
        assert at_deadline.json()["code"] == "SUBMISSION_DEADLINE_PASSED"
        monkeypatch.setattr(service, "_now", lambda: fixed - timedelta(seconds=1))
        uploaded = upload_version(student, sw.attempt_id, idempotency_key="deadline-2")
        assert uploaded.status_code == 201, uploaded.text
        version = uploaded.json()["version"]
        submission_id = version["submission_id"]
        version_id = version["id"]

        for status in (
            ThesisAttemptStatus.APPROVED_FOR_DEFENCE,
            ThesisAttemptStatus.EXPIRED,
            ThesisAttemptStatus.CANCELLED,
            ThesisAttemptStatus.CLOSED,
            ThesisAttemptStatus.DEFENDED,
        ):
            with database.write_session() as session:
                attempt = session.get(ThesisAttempt, sw.attempt_id)
                assert attempt is not None
                attempt.status = status.value
            blocked = upload_version(
                student,
                sw.attempt_id,
                manuscript=("v2.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
                expected_active_version_id=version_id,
                idempotency_key=f"status-{status.value}",
            )
            assert blocked.status_code == 409, (status, blocked.text)
            assert blocked.json()["code"] == "ATTEMPT_NOT_SUBMITTABLE"
        with database.write_session() as session:
            attempt = session.get(ThesisAttempt, sw.attempt_id)
            assert attempt is not None
            attempt.status = ThesisAttemptStatus.UNDER_REVIEW.value

        with database.read_session() as session:
            student_user = session.scalar(
                select(User).where(User.login_id == sw.student_email.split("@")[0])
            )
            assert student_user is not None
            student_user_id = student_user.id
        with database.write_session() as session:
            locked = lock_submission_for_approval(
                session,
                attempt_id=sw.attempt_id,
                version_id=version_id,
                at=utc_now(),
                actor_user_id=student_user_id,
            )
            assert locked.status == SubmissionStatus.LOCKED.value
            assert locked.locked_at is not None
            assert locked.locked_by_user_id == student_user_id
            assert locked.version >= 2
            session_version = session.get(SubmissionVersion, version_id)
            assert session_version is not None
            assert session_version.approved_at is not None
            audit = session.scalar(
                select(AuditEvent).where(
                    AuditEvent.action == "submission.locked",
                    AuditEvent.entity_id == submission_id,
                )
            )
            assert audit is not None
        with database.write_session() as session:
            with pytest.raises(SubmissionLifecycleError) as locked_twice:
                lock_submission_for_approval(
                    session,
                    attempt_id=sw.attempt_id,
                    version_id=version_id,
                    at=utc_now(),
                    actor_user_id=student_user_id,
                )
            assert locked_twice.value.code == "SUBMISSION_LOCKED"

        after_lock = upload_version(
            student,
            sw.attempt_id,
            manuscript=("v2.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
            expected_active_version_id=version_id,
            idempotency_key="locked-1",
        )
        assert after_lock.status_code == 409, after_lock.text
        assert after_lock.json()["code"] == "SUBMISSION_LOCKED"

    with database.read_session() as session:
        file_row = session.scalar(
            select(FileObject).where(
                FileObject.submission_version_id == version_id,
                FileObject.file_kind == SubmissionFileKind.MANUSCRIPT.value,
            )
        )
        assert file_row is not None
        storage_key = file_row.storage_key
    object_path = LocalContentAddressedStorage(service.settings.files_root).root / storage_key
    original_bytes = object_path.read_bytes()
    object_path.unlink()
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        missing_download = student.get(f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT")
        assert missing_download.status_code == 500, missing_download.text
        assert missing_download.json()["code"] == "SUBMISSION_FILE_INTEGRITY_ERROR"
        object_path.write_bytes(original_bytes + b"size")
        damaged_download = student.get(f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT")
        assert damaged_download.status_code == 500, damaged_download.text
        object_path.write_bytes(original_bytes)
        monkeypatch.setattr(
            service.storage,
            "check_object",
            lambda *args, **kwargs: (_ for _ in ()).throw(
                StorageUnavailableError("storage offline")
            ),
        )
        unavailable = student.get(f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT")
        assert unavailable.status_code == 503, unavailable.text
        assert unavailable.json()["code"] == "SUBMISSION_STORAGE_UNAVAILABLE"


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


class FakeUpload:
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


def _direct_upload(
    service: SubmissionService,
    actor: Actor,
    attempt_id: str,
    *,
    content: bytes = PDF_BYTES,
    filename: str = "manuscript.pdf",
    expected_active_version_id: str | None = None,
    key: str = "key",
):
    async def run():
        upload = FakeUpload(filename, content, "application/pdf")
        try:
            return await service.upload_submission(
                actor,
                attempt_id,
                file_parts=[("manuscript", upload)],  # type: ignore[list-item]
                expected_active_version_id=expected_active_version_id,
                idempotency_key=key,
                context=RequestContext(request_id=f"req-{key}"),
            )
        finally:
            await upload.close()

    try:
        return ("ok", asyncio.run(run()))
    except ProblemException as exc:
        return ("error", exc.status_code, exc.code.value)


def _parallel_upload(service, actor, actions):
    del actor
    barrier = Barrier(2)
    original_precheck = service._precheck_upload

    def wrapped_precheck(*args, **kwargs):
        result = original_precheck(*args, **kwargs)
        barrier.wait(timeout=15)
        return result

    service._precheck_upload = wrapped_precheck  # type: ignore[method-assign]

    def worker(action):
        return action()

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            return list(executor.map(worker, actions))
    finally:
        del service._precheck_upload


def test_concurrent_uploads_replacements_and_same_key_retries(
    app: FastAPI,
    database: Database,
) -> None:
    service = app.state.submission_service
    sw = create_submission_world(database, prefix="P32H")
    actor = _student_actor(database, sw.student_email)
    responses = _parallel_upload(
        service,
        actor,
        [
            lambda: _direct_upload(service, actor, sw.attempt_id, key="concat-first-a"),
            lambda: _direct_upload(service, actor, sw.attempt_id, key="concat-first-b"),
        ],
    )
    assert sorted(item[0] for item in responses) == ["error", "ok"]
    assert [item[1:] for item in responses if item[0] == "error"] == [(409, "STALE_VERSION")]
    with database.read_session() as session:
        assert session.scalar(select(func.count()).select_from(Submission)) == 1
        assert session.scalar(select(func.count()).select_from(SubmissionVersion)) == 1
        assert session.scalar(select(func.count()).select_from(FileObject)) == 1
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(AuditEvent.action == "submission.version.uploaded")
            )
            == 1
        )

    sw_retry = create_submission_world(database, prefix="P32I")
    retry_actor = _student_actor(database, sw_retry.student_email)
    responses = _parallel_upload(
        service,
        retry_actor,
        [
            lambda: _direct_upload(service, retry_actor, sw_retry.attempt_id, key="same-key"),
            lambda: _direct_upload(service, retry_actor, sw_retry.attempt_id, key="same-key"),
        ],
    )
    assert all(item[0] == "ok" for item in responses)
    assert sorted(item[1].replayed for item in responses) == [False, True]
    with database.read_session() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(SubmissionVersion)
                .where(SubmissionVersion.upload_idempotency_key == "same-key")
            )
            == 1
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(
                    AuditEvent.action == "submission.version.uploaded",
                    AuditEvent.entity_id.in_(
                        select(SubmissionVersion.id).where(
                            SubmissionVersion.upload_idempotency_key == "same-key"
                        )
                    ),
                )
            )
            == 1
        )

    sw_replace = create_submission_world(database, prefix="P32J")
    replace_actor = _student_actor(database, sw_replace.student_email)
    first = _direct_upload(service, replace_actor, sw_replace.attempt_id, key="base-key")
    assert first[0] == "ok"
    active_id = first[1].version.id
    responses = _parallel_upload(
        service,
        replace_actor,
        [
            lambda: _direct_upload(
                service,
                replace_actor,
                sw_replace.attempt_id,
                content=PDF_BYTES_REPLACEMENT,
                expected_active_version_id=active_id,
                key="replace-a",
            ),
            lambda: _direct_upload(
                service,
                replace_actor,
                sw_replace.attempt_id,
                content=b"%PDF-1.4\nother replacement\n%%EOF\n",
                filename="v2-alt.pdf",
                expected_active_version_id=active_id,
                key="replace-b",
            ),
        ],
    )
    assert sorted(item[0] for item in responses) == ["error", "ok"]
    assert [item[1:] for item in responses if item[0] == "error"] == [(409, "STALE_VERSION")]
    with database.read_session() as session:
        submission = session.scalar(
            select(Submission).where(Submission.attempt_id == sw_replace.attempt_id)
        )
        assert submission is not None
        versions = list(
            session.scalars(
                select(SubmissionVersion).where(SubmissionVersion.submission_id == submission.id)
            ).all()
        )
        assert len(versions) == 2
        assert sum(1 for row in versions if row.status == "ACTIVE") == 1
        assert sum(1 for row in versions if row.status == "SUPERSEDED") == 1
        assert (
            len(
                list(
                    session.scalars(
                        select(FileObject).where(
                            FileObject.submission_version_id.in_([row.id for row in versions])
                        )
                    ).all()
                )
            )
            == 2
        )
