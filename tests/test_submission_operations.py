"""P3.2 storage port, migration, cleanup, CLI, metrics, and backup tests."""

from __future__ import annotations

import hashlib
import json
import logging
import stat
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import inspect, select, text

from backend.cli import files as files_cli
from backend.cli.backup import create_backup, restore_backup, verify_backup
from backend.config import Settings
from backend.main import create_app
from backend.modules.submissions.cleanup import (
    prune_submission_storage,
    submission_storage_status,
    verify_submission_storage,
)
from backend.modules.submissions.models import FileObject
from backend.modules.submissions.storage import (
    LocalContentAddressedStorage,
    StorageError,
    StorageIntegrityError,
)
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI, head_revision
from tests.p31_support import PASSWORD
from tests.p32_support import (
    PDF_BYTES,
    create_submission_world,
    logged_in_client,
    touch_file,
    upload_version,
)


def _alembic_config(database_url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


def test_0041_migration_preserves_p31_and_downgrades(database_url: str) -> None:
    from tests.test_term_enrolment_migration import _seed_0039

    command.upgrade(_alembic_config(database_url), "0039_topic_request_access")
    _seed_0039(database_url)
    command.upgrade(_alembic_config(database_url), "head")
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            inspector = inspect(connection)
            assert {"submission", "submission_version", "file_object"} <= set(
                inspector.get_table_names()
            )
            columns = {column["name"] for column in inspector.get_columns("submission")}
            assert {"attempt_id", "status", "locked_at", "locked_by_user_id", "version"} <= columns
            version_columns = {
                column["name"] for column in inspector.get_columns("submission_version")
            }
            assert {
                "submission_id",
                "version_number",
                "status",
                "upload_idempotency_key",
                "upload_fingerprint",
                "superseded_at",
                "approved_at",
            } <= version_columns
            file_columns = {column["name"] for column in inspector.get_columns("file_object")}
            assert {
                "submission_version_id",
                "file_kind",
                "original_filename",
                "media_type",
                "size_bytes",
                "sha256",
                "storage_key",
            } <= file_columns
            assert inspector.get_foreign_keys("file_object")
    finally:
        database.dispose()

    command.downgrade(_alembic_config(database_url), "0040_term_enrolment_lifecycle")
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
            assert not ({"submission", "submission_version", "file_object"} & tables)
            assert "term_enrolment" in tables
        with database.read_session() as session:
            assert session.scalar(text("SELECT count(*) FROM term_enrolment")) == 2
            assert session.scalar(text("SELECT count(*) FROM thesis_attempt")) == 3
    finally:
        database.dispose()

    command.upgrade(_alembic_config(database_url), "head")
    database = Database(database_url)
    try:
        with database.read_session() as session:
            assert session.scalar(text("SELECT count(*) FROM term_enrolment")) == 2
            assert (
                session.scalar(text("SELECT version_num FROM alembic_version")) == head_revision()
            )
    finally:
        database.dispose()


def test_local_storage_port_permissions_content_addressing_and_safety(tmp_path: Path) -> None:
    storage = LocalContentAddressedStorage(tmp_path / "files")
    payload = PDF_BYTES
    checksum = hashlib.sha256(payload).hexdigest()
    temp = storage.create_temp_path()
    assert temp.parent == storage.tmp_dir
    assert stat.S_IMODE(temp.stat().st_mode) == 0o600
    assert stat.S_IMODE(storage.tmp_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(storage.objects_dir.stat().st_mode) == 0o700
    temp.write_bytes(payload)
    key = storage.finalize(temp, sha256=checksum, size_bytes=len(payload))
    assert key == f"objects/sha256/{checksum[:2]}/{checksum[2:]}"
    assert not temp.exists()
    object_path = storage.root / key
    assert object_path.is_file()
    assert stat.S_IMODE(object_path.stat().st_mode) == 0o600
    assert storage.verify_object(key, expected_size=len(payload), expected_sha256=checksum)
    assert (
        storage.reference_problem(key, expected_size=len(payload), expected_sha256=checksum) is None
    )
    storage.check_object(key, expected_size=len(payload))
    with storage.open_read(key) as handle:
        assert handle.read() == payload
    assert list(storage.iter_objects()) == [(key, object_path)]

    # Same content finalizes to the same key and remains readable.
    temp2 = storage.reserve_temp_path()
    temp2.write_bytes(payload)
    assert storage.finalize(temp2, sha256=checksum, size_bytes=len(payload)) == key
    assert len(list(storage.iter_objects())) == 1

    # Hash mismatch and missing temporary files are refused.
    temp3 = storage.create_temp_path()
    temp3.write_bytes(b"tampered")
    with pytest.raises(StorageIntegrityError):
        storage.finalize(
            temp3,
            sha256=hashlib.sha256(payload).hexdigest(),
            size_bytes=len(payload),
        )
    storage.remove_temp(temp3)
    assert not temp3.exists()

    # Symlinks in the staging area are refused.
    target = tmp_path / "outside.bin"
    target.write_bytes(payload)
    symlink = storage.create_temp_path()
    symlink.unlink()
    symlink.symlink_to(target)
    with pytest.raises(StorageIntegrityError):
        storage.finalize(symlink, sha256=checksum, size_bytes=len(payload))
    with pytest.raises(StorageError):
        storage.remove_temp(symlink)
    assert target.exists()

    with pytest.raises(StorageError):
        storage.open_read("../outside.bin")
    assert storage.delete_object(key) is True
    assert not object_path.exists()
    assert storage.delete_object(key) is False


def test_cleanup_status_verify_cli_and_batch_bounds(
    app: FastAPI,
    database: Database,
    app_settings: Settings,
    database_url: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    origin = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    sw = create_submission_world(database, prefix="P32OPS")
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        uploaded = upload_version(student, sw.attempt_id, idempotency_key="ops-1")
        assert uploaded.status_code == 201, uploaded.text
        version_id = uploaded.json()["version"]["id"]
    service = app.state.submission_service
    storage = service.storage
    with database.read_session() as session:
        file_row = session.scalar(
            select(FileObject).where(FileObject.submission_version_id == version_id)
        )
        assert file_row is not None
        referenced_key = file_row.storage_key
    referenced_path = storage.root / referenced_key
    touch_file(referenced_path, origin - timedelta(days=30))

    orphan_payload = b"orphan payload bytes"
    orphan_temp = storage.create_temp_path()
    orphan_temp.write_bytes(orphan_payload)
    orphan_key = storage.finalize(
        orphan_temp,
        sha256=hashlib.sha256(orphan_payload).hexdigest(),
        size_bytes=len(orphan_payload),
    )
    orphan_path = storage.root / orphan_key
    touch_file(orphan_path, origin - timedelta(days=30))

    temp_paths = []
    for _ in range(3):
        temp = storage.create_temp_path()
        temp.write_bytes(b"old temp")
        touch_file(temp, origin - timedelta(days=5))
        temp_paths.append(temp)

    settings = app_settings.model_copy(
        update={
            "submission_cleanup_batch_size": 2,
            "submission_temp_ttl_minutes": 60,
            "submission_orphan_grace_minutes": 60,
        }
    )
    dry = prune_submission_storage(
        database,
        settings,
        storage=storage,
        now=origin,
        apply=False,
        batch_size=2,
    )
    assert dry.applied is False
    assert dry.temp_candidates == 2
    assert dry.orphan_candidates == 0
    assert dry.total == 0
    assert all(path.exists() for path in temp_paths)
    assert orphan_path.exists()

    first = prune_submission_storage(
        database,
        settings,
        storage=storage,
        now=origin,
        apply=True,
        batch_size=2,
    )
    assert first.temp_removed == 2
    assert first.orphan_removed == 0
    assert sum(path.exists() for path in temp_paths) == 1
    second = prune_submission_storage(
        database,
        settings,
        storage=storage,
        now=origin,
        apply=True,
        batch_size=2,
    )
    assert second.temp_removed == 1
    assert second.orphan_removed == 1
    assert not orphan_path.exists()
    assert referenced_path.exists()

    status = submission_storage_status(database, settings, storage=storage)
    assert status["file_objects"] == 1
    assert status["usage_bytes"]["MANUSCRIPT"] == len(PDF_BYTES)
    assert status["budget_bytes"]["MANUSCRIPT"] == 40_000_000_000
    assert status["warning"]["MANUSCRIPT"] is False
    assert status["temp_files"] == 0
    assert status["unreferenced_objects"] == 0
    report = verify_submission_storage(database, settings, storage=storage)
    assert report.ok is True

    rc = files_cli.main(
        [
            "--database-url",
            database_url,
            "--files-root",
            str(settings.files_root),
            "status",
        ]
    )
    assert rc == 0
    cli_status = json.loads(capsys.readouterr().out)
    assert cli_status["usage_bytes"]["MANUSCRIPT"] == len(PDF_BYTES)

    corrupt = bytearray(referenced_path.read_bytes())
    corrupt[0] ^= 0x01
    referenced_path.write_bytes(bytes(corrupt))
    verify_rc = files_cli.main(
        [
            "--database-url",
            database_url,
            "verify",
            "--files-root",
            str(settings.files_root),
        ]
    )
    assert verify_rc == 1
    verify_output = json.loads(capsys.readouterr().out)
    assert verify_output["ok"] is False
    assert verify_output["issues"][0]["problem"] == "CHECKSUM_MISMATCH"
    referenced_path.write_bytes(PDF_BYTES)

    cli_orphan = storage.create_temp_path()
    cli_orphan.write_bytes(b"orphan cli")
    cli_orphan_key = storage.finalize(
        cli_orphan,
        sha256=hashlib.sha256(b"orphan cli").hexdigest(),
        size_bytes=len(b"orphan cli"),
    )
    cli_orphan_path = storage.root / cli_orphan_key
    old = datetime.now(UTC) - timedelta(days=2)
    touch_file(cli_orphan_path, old)
    dry_rc = files_cli.main(
        [
            "--database-url",
            database_url,
            "--files-root",
            str(settings.files_root),
            "cleanup",
        ]
    )
    assert dry_rc == 0
    dry_report = json.loads(capsys.readouterr().out)
    assert dry_report["mode"] == "dry-run"
    assert dry_report["removed"] == 0
    assert cli_orphan_path.exists()
    apply_rc = files_cli.main(
        [
            "--database-url",
            database_url,
            "--files-root",
            str(settings.files_root),
            "cleanup",
            "--apply",
        ]
    )
    assert apply_rc == 0
    apply_report = json.loads(capsys.readouterr().out)
    assert apply_report["mode"] == "apply"
    assert apply_report["orphan_removed"] == 1
    assert not cli_orphan_path.exists()


def test_metrics_capacity_warning_and_upload_log(
    app: FastAPI,
    client: TestClient,
    database: Database,
    app_settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    sw = create_submission_world(database, prefix="P32MET")
    service = app.state.submission_service
    limited = app_settings.model_copy(
        update={
            "submission_manuscript_budget_bytes": len(PDF_BYTES),
            "submission_manuscript_max_bytes": len(PDF_BYTES),
            "submission_capacity_warning_percent": 80,
        }
    )
    app.state.settings = limited
    service.settings = limited
    cleanup_logger = logging.getLogger("backend.modules.submissions.cleanup")
    previous_level = cleanup_logger.level
    previous_disabled = cleanup_logger.disabled
    cleanup_logger.setLevel(logging.WARNING)
    cleanup_logger.disabled = False
    try:
        with (
            caplog.at_level(
                logging.WARNING,
                logger="backend.modules.submissions.cleanup",
            ),
            logged_in_client(app, sw.student_email, sw.student_password) as student,
        ):
            uploaded = upload_version(student, sw.attempt_id, idempotency_key="metrics-1")
            assert uploaded.status_code == 201, uploaded.text
    finally:
        cleanup_logger.setLevel(previous_level)
        cleanup_logger.disabled = previous_disabled
    warnings = [
        record
        for record in caplog.records
        if record.getMessage() == "submission storage capacity warning"
    ]
    assert warnings
    assert getattr(warnings[0], "kind", None) == "MANUSCRIPT"
    assert getattr(warnings[0], "usage_bytes", None) == len(PDF_BYTES)
    assert getattr(warnings[0], "budget_bytes", None) == len(PDF_BYTES)
    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    body = metrics.text
    assert f'tfemngr_submission_storage_bytes{{kind="MANUSCRIPT"}} {len(PDF_BYTES)}' in body
    assert f'tfemngr_submission_storage_budget_bytes{{kind="MANUSCRIPT"}} {len(PDF_BYTES)}' in body
    assert 'tfemngr_submission_storage_warning{kind="MANUSCRIPT"} 1' in body
    assert 'tfemngr_submission_storage_bytes{kind="AUXILIARY"} 0' in body


def test_backup_restore_includes_submission_files(
    app: FastAPI,
    database: Database,
    app_settings: Settings,
    tmp_path: Path,
) -> None:
    sw = create_submission_world(database, prefix="P32BAK")
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        uploaded = upload_version(student, sw.attempt_id, idempotency_key="backup-1")
        assert uploaded.status_code == 201, uploaded.text
        version_id = uploaded.json()["version"]["id"]
    backup = create_backup(
        database_url=app_settings.database_url,
        files_root=app_settings.files_root,
        backup_root=tmp_path / "backups",
    )
    manifest = verify_backup(backup)
    file_entries = manifest["files"]
    assert any(entry["path"].startswith("objects/sha256/") for entry in file_entries)
    with database.read_session() as session:
        file_row = session.scalar(
            select(FileObject).where(FileObject.submission_version_id == version_id)
        )
        assert file_row is not None
        live_object = Path(app_settings.files_root) / file_row.storage_key
    live_object.write_bytes(b"corrupted live copy")

    restored_db = tmp_path / "restored" / "tfemngr.db"
    restored_files = tmp_path / "restored" / "files"
    restore_backup(
        backup_path=backup,
        database_url=f"sqlite:///{restored_db}",
        files_root=restored_files,
    )
    restored_settings = Settings(
        environment="test",
        log_level="WARNING",
        database_url=f"sqlite:///{restored_db}",
        runtime_dir=str(tmp_path / "restored-runtime"),
        files_root=str(restored_files),
        secret_key=SecretStr("restored-test-secret"),
        web_origins="http://localhost:5173",
    )
    restored_app = create_app(restored_settings)
    with TestClient(restored_app) as restored_client:
        login = restored_client.post(
            "/api/v1/auth/login",
            json={
                "login_id": sw.student_email.split("@")[0],
                "password": PASSWORD,
            },
        )
        assert login.status_code == 200, login.text
        download = restored_client.get(f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT")
        assert download.status_code == 200, download.text
        assert download.content == PDF_BYTES
