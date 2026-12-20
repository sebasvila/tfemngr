"""P3.6 targeted per-file size-limit boundary tests."""

from __future__ import annotations

from sqlalchemy import func, select

from backend.cli.fixtures.files import synthetic_auxiliary_zip, synthetic_pdf
from backend.main import create_app
from backend.modules.submissions.models import FileObject, SubmissionVersion
from backend.modules.submissions.storage import LocalContentAddressedStorage
from backend.platform.db import Database
from tests.p32_support import (
    create_submission_world,
    logged_in_client,
    upload_version,
)


def _client_for(app_settings, **overrides):
    settings = app_settings.model_copy(update=overrides)
    app = create_app(settings)
    return app, settings


def test_manuscript_limit_boundaries_preserve_active_version_and_cleanup(
    app_settings,
    database: Database,
) -> None:
    limit = 8192
    app, settings = _client_for(
        app_settings,
        submission_manuscript_max_bytes=limit,
        submission_auxiliary_max_bytes=4096,
    )
    sw = create_submission_world(database, prefix="P36LM")
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        first = synthetic_pdf("P36LM-v1", exact_size=limit - 1)
        accepted = upload_version(
            student,
            sw.attempt_id,
            manuscript=(first.filename, first.content, first.media_type),
            idempotency_key="p36-lm-1",
        )
        assert accepted.status_code == 201, accepted.text
        first_version = accepted.json()["version"]
        assert first_version["files"][0]["size_bytes"] == limit - 1
        assert first_version["files"][0]["sha256"] == first.sha256

        at_limit = synthetic_pdf("P36LM-v2", exact_size=limit)
        accepted_at_limit = upload_version(
            student,
            sw.attempt_id,
            manuscript=(at_limit.filename, at_limit.content, at_limit.media_type),
            expected_active_version_id=first_version["id"],
            idempotency_key="p36-lm-2",
        )
        assert accepted_at_limit.status_code == 201, accepted_at_limit.text
        active = accepted_at_limit.json()["version"]
        assert active["files"][0]["size_bytes"] == limit

        over = synthetic_pdf("P36LM-v3", exact_size=limit + 1)
        rejected = upload_version(
            student,
            sw.attempt_id,
            manuscript=(over.filename, over.content, over.media_type),
            expected_active_version_id=active["id"],
            idempotency_key="p36-lm-3",
        )
        assert rejected.status_code == 413, rejected.text
        assert rejected.json()["code"] == "SUBMISSION_FILE_TOO_LARGE"

    with database.read_session() as session:
        versions = list(
            session.scalars(
                select(SubmissionVersion).where(SubmissionVersion.id == active["id"])
            ).all()
        )
        assert len(versions) == 1
        total_versions = int(
            session.scalar(select(func.count()).select_from(SubmissionVersion)) or 0
        )
        assert total_versions == 2
        manuscript = session.scalar(
            select(FileObject).where(
                FileObject.submission_version_id == active["id"],
                FileObject.file_kind == "MANUSCRIPT",
            )
        )
        assert manuscript is not None and manuscript.size_bytes == limit
    storage = LocalContentAddressedStorage(settings.files_root)
    assert list(storage.iter_temp_files()) == []


def test_auxiliary_limit_boundaries_preserve_active_version_and_cleanup(
    app_settings,
    database: Database,
) -> None:
    limit = 4096
    app, settings = _client_for(
        app_settings,
        submission_manuscript_max_bytes=8192,
        submission_auxiliary_max_bytes=limit,
    )
    sw = create_submission_world(database, prefix="P36LA")
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        manuscript = synthetic_pdf("P36LA-ms")
        first_aux = synthetic_auxiliary_zip("P36LA-aux1", exact_size=limit - 1)
        accepted = upload_version(
            student,
            sw.attempt_id,
            manuscript=(manuscript.filename, manuscript.content, manuscript.media_type),
            auxiliary=(first_aux.filename, first_aux.content, first_aux.media_type),
            idempotency_key="p36-la-1",
        )
        assert accepted.status_code == 201, accepted.text
        active = accepted.json()["version"]
        aux_file = next(item for item in active["files"] if item["file_kind"] == "AUXILIARY")
        assert aux_file["size_bytes"] == limit - 1
        assert aux_file["sha256"] == first_aux.sha256

        at_limit = synthetic_auxiliary_zip("P36LA-aux2", exact_size=limit)
        accepted_at_limit = upload_version(
            student,
            sw.attempt_id,
            manuscript=(manuscript.filename, manuscript.content, manuscript.media_type),
            auxiliary=(at_limit.filename, at_limit.content, at_limit.media_type),
            expected_active_version_id=active["id"],
            idempotency_key="p36-la-2",
        )
        assert accepted_at_limit.status_code == 201, accepted_at_limit.text
        active_at_limit = accepted_at_limit.json()["version"]

        over = synthetic_auxiliary_zip("P36LA-aux3", exact_size=limit + 1)
        rejected = upload_version(
            student,
            sw.attempt_id,
            manuscript=(manuscript.filename, manuscript.content, manuscript.media_type),
            auxiliary=(over.filename, over.content, over.media_type),
            expected_active_version_id=active_at_limit["id"],
            idempotency_key="p36-la-3",
        )
        assert rejected.status_code == 413, rejected.text
        assert rejected.json()["code"] == "SUBMISSION_FILE_TOO_LARGE"

    with database.read_session() as session:
        current = session.get(SubmissionVersion, active_at_limit["id"])
        assert current is not None and current.status == "ACTIVE"
        total_versions = int(
            session.scalar(select(func.count()).select_from(SubmissionVersion)) or 0
        )
        assert total_versions == 2
        aux = session.scalar(
            select(FileObject).where(
                FileObject.submission_version_id == active_at_limit["id"],
                FileObject.file_kind == "AUXILIARY",
            )
        )
        assert aux is not None and aux.size_bytes == limit
    storage = LocalContentAddressedStorage(settings.files_root)
    assert list(storage.iter_temp_files()) == []
