"""Backup, verification, and clean restore tests for WP7."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import select

from backend.cli.backup import (
    BackupError,
    create_backup,
    restore_backup,
    sqlite_path_from_url,
    verify_backup,
)
from backend.modules.reference.models import Degree
from backend.platform.db import Database
from backend.platform.schema import head_revision


def test_backup_verify_and_restore_roundtrip(
    migrated_database_url: str,
    tmp_path: Path,
) -> None:
    database = Database(migrated_database_url)
    try:
        with database.write_session() as session:
            session.add(
                Degree(
                    code="BACKUP",
                    name="Backup degree",
                    level="MASTER",
                )
            )
    finally:
        database.dispose()

    files_root = tmp_path / "files"
    (files_root / "theses").mkdir(parents=True)
    (files_root / "theses" / "manuscript.pdf").write_bytes(b"durable manuscript")
    backup_root = tmp_path / "backups"

    backup = create_backup(
        database_url=migrated_database_url,
        files_root=files_root,
        backup_root=backup_root,
        retention=2,
    )
    manifest = verify_backup(backup)
    assert manifest["format_version"] == 1
    assert manifest["schema_revision"] == head_revision()
    assert backup.name.startswith("tfemngr-backup-")

    restored_database = tmp_path / "restored" / "tfemngr.db"
    restored_files = tmp_path / "restored" / "files"
    restore_backup(
        backup_path=backup,
        database_url=f"sqlite:///{restored_database}",
        files_root=restored_files,
    )

    restored = Database(f"sqlite:///{restored_database}")
    try:
        with restored.read_session() as session:
            degree = session.scalar(select(Degree).where(Degree.code == "BACKUP"))
            assert degree is not None
            assert degree.name == "Backup degree"
    finally:
        restored.dispose()
    assert (restored_files / "theses" / "manuscript.pdf").read_bytes() == b"durable manuscript"


def test_backup_detects_tampering(
    migrated_database_url: str,
    tmp_path: Path,
) -> None:
    files_root = tmp_path / "files"
    files_root.mkdir()
    (files_root / "evidence.txt").write_text("original", encoding="utf-8")
    backup = create_backup(
        database_url=migrated_database_url,
        files_root=files_root,
        backup_root=tmp_path / "backups",
    )
    (backup / "files" / "evidence.txt").write_text("tampered", encoding="utf-8")

    with pytest.raises(BackupError, match="checksum mismatch"):
        verify_backup(backup)


def test_restore_refuses_an_existing_destination_unless_forced(
    migrated_database_url: str,
    tmp_path: Path,
) -> None:
    backup = create_backup(
        database_url=migrated_database_url,
        files_root=tmp_path / "files",
        backup_root=tmp_path / "backups",
    )
    destination = tmp_path / "existing" / "tfemngr.db"
    destination.parent.mkdir()
    destination.write_bytes(b"do not overwrite")

    with pytest.raises(BackupError, match="already exists"):
        restore_backup(
            backup_path=backup,
            database_url=f"sqlite:///{destination}",
            files_root=tmp_path / "existing" / "files",
        )

    restore_backup(
        backup_path=backup,
        database_url=f"sqlite:///{destination}",
        files_root=tmp_path / "existing" / "files",
        force=True,
    )
    assert destination.read_bytes()[:16] == b"SQLite format 3\x00"


def test_sqlite_path_from_url_rejects_non_file_databases() -> None:
    with pytest.raises(BackupError, match="file-backed SQLite"):
        sqlite_path_from_url("sqlite:///:memory:")
    with pytest.raises(BackupError, match="file-backed SQLite"):
        sqlite_path_from_url("postgresql://user:pass@example.com/tfemngr")
