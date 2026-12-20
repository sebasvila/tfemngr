"""P3.6 backup/restore checksum and restored submission download evidence."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from fastapi import FastAPI
from sqlalchemy import select

from backend.cli.backup import BackupError, create_backup, restore_backup, verify_backup
from backend.cli.fixtures.files import synthetic_auxiliary_zip, synthetic_pdf
from backend.config import Settings
from backend.modules.submissions.cleanup import verify_submission_storage
from backend.modules.submissions.models import FileObject
from backend.platform.db import Database
from tests.p32_support import create_submission_world, logged_in_client, upload_version


def _restored_settings(
    settings: Settings, database_url: str, files_root: Path, tmp_path: Path
) -> Settings:
    return settings.model_copy(
        update={
            "database_url": database_url,
            "runtime_dir": str(tmp_path / "restored-runtime"),
            "files_root": str(files_root),
        }
    )


def test_backup_restore_multiversion_files_checksums_and_tamper_detection(
    app: FastAPI,
    database: Database,
    app_settings: Settings,
    tmp_path: Path,
) -> None:
    sw = create_submission_world(database, prefix="P36BAK")
    first_pdf = synthetic_pdf("P36-BACKUP-V1")
    second_pdf = synthetic_pdf("P36-BACKUP-V2")
    auxiliary = synthetic_auxiliary_zip("P36-BACKUP-AUX")
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        first = upload_version(
            student,
            sw.attempt_id,
            manuscript=(first_pdf.filename, first_pdf.content, first_pdf.media_type),
            idempotency_key="p36-backup-v1",
        )
        assert first.status_code == 201, first.text
        first_version = first.json()["version"]
        second = upload_version(
            student,
            sw.attempt_id,
            manuscript=(second_pdf.filename, second_pdf.content, second_pdf.media_type),
            auxiliary=(auxiliary.filename, auxiliary.content, auxiliary.media_type),
            expected_active_version_id=first_version["id"],
            idempotency_key="p36-backup-v2",
        )
        assert second.status_code == 201, second.text
        second_version = second.json()["version"]
        assert first_version["id"] != second_version["id"]

    backup_root = tmp_path / "backups"
    backup = create_backup(
        database_url=app_settings.database_url,
        files_root=app_settings.files_root,
        backup_root=backup_root,
    )
    manifest = verify_backup(backup)
    file_entries = manifest["files"]
    assert isinstance(file_entries, list)
    assert len(file_entries) == 3
    backed_up_keys = set()
    for entry in file_entries:
        assert isinstance(entry, dict)
        relative = str(entry["path"])
        backed_up_keys.add(relative)
        content = (backup / "files" / relative).read_bytes()
        assert hashlib.sha256(content).hexdigest() == entry["sha256"]
    assert first_pdf.sha256 in {key.split("/")[-2] + key.split("/")[-1] for key in backed_up_keys}
    assert second_pdf.sha256 in {key.split("/")[-2] + key.split("/")[-1] for key in backed_up_keys}
    assert auxiliary.sha256 in {key.split("/")[-2] + key.split("/")[-1] for key in backed_up_keys}

    restored_db = tmp_path / "restored" / "tfemngr.db"
    restored_files = tmp_path / "restored" / "files"
    restore_backup(
        backup_path=backup,
        database_url=f"sqlite:///{restored_db}",
        files_root=restored_files,
    )
    restored_settings = _restored_settings(
        app_settings,
        f"sqlite:///{restored_db}",
        restored_files,
        tmp_path,
    )
    from backend.main import create_app

    restored_database = Database(restored_settings.database_url)
    try:
        report = verify_submission_storage(restored_database, restored_settings)
        assert report.ok is True
        assert report.referenced_objects == 3
        assert report.issues == []
        assert report.orphan_keys == []
        with restored_database.read_session() as session:
            rows = list(session.scalars(select(FileObject)).all())
            assert len(rows) == 3
            assert {row.sha256 for row in rows} == {
                first_pdf.sha256,
                second_pdf.sha256,
                auxiliary.sha256,
            }
    finally:
        restored_database.dispose()

    restored_app = create_app(restored_settings)
    with logged_in_client(
        restored_app,
        sw.student_email,
        sw.student_password,
    ) as restored_student:
        for version_id, kind, expected in (
            (first_version["id"], "MANUSCRIPT", first_pdf.content),
            (second_version["id"], "MANUSCRIPT", second_pdf.content),
            (second_version["id"], "AUXILIARY", auxiliary.content),
        ):
            response = restored_student.get(
                f"/api/v1/submission-versions/{version_id}/files/{kind}"
            )
            assert response.status_code == 200, response.text
            assert response.content == expected
            assert (
                hashlib.sha256(response.content).hexdigest() == hashlib.sha256(expected).hexdigest()
            )

    tamper_content = backup / "files" / str(file_entries[0]["path"])
    original = tamper_content.read_bytes()
    tamper_content.write_bytes(original[:-1] + bytes([original[-1] ^ 0xFF]))
    with pytest.raises(BackupError, match="checksum mismatch"):
        verify_backup(backup)
    rejected_db = tmp_path / "rejected" / "tfemngr.db"
    rejected_files = tmp_path / "rejected" / "files"
    with pytest.raises(BackupError, match="checksum mismatch"):
        restore_backup(
            backup_path=backup,
            database_url=f"sqlite:///{rejected_db}",
            files_root=rejected_files,
        )
    assert not rejected_db.exists()
    assert not rejected_files.exists()
