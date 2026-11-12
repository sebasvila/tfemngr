"""Durable database and file-volume backup, verification, restore, and sidecar."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import shutil
import signal
import sqlite3
import time
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from types import FrameType
from uuid import uuid4

from sqlalchemy.engine import make_url

from backend import __version__
from backend.config import settings
from backend.platform.logging import configure_logging
from backend.platform.schema import head_revision

logger = logging.getLogger(__name__)

BACKUP_PREFIX = "tfemngr-backup-"
MANIFEST_NAME = "manifest.json"
DATABASE_NAME = "database.sqlite"
FILES_DIRECTORY = "files"
MANIFEST_FORMAT_VERSION = 1
HEARTBEAT_INTERVAL_SECONDS = 60


class BackupError(RuntimeError):
    """A backup cannot be created, verified, or restored safely."""


def sqlite_path_from_url(database_url: str) -> Path:
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        raise BackupError("backup requires a file-backed SQLite database URL")
    return Path(url.database).expanduser()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _file_entries(root: Path) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    if not root.exists():
        return entries
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise BackupError(f"symbolic links are not allowed in the file volume: {path}")
        if not path.is_file():
            continue
        entries.append(
            {
                "path": path.relative_to(root).as_posix(),
                "sha256": _sha256(path),
                "bytes": path.stat().st_size,
            }
        )
    return entries


def _schema_revision(database_path: Path) -> str | None:
    connection = sqlite3.connect(f"file:{database_path}?mode=ro", uri=True)
    try:
        row = connection.execute("SELECT version_num FROM alembic_version").fetchone()
        return str(row[0]) if row else None
    except sqlite3.DatabaseError:
        return None
    finally:
        connection.close()


def _integrity_check(database_path: Path) -> None:
    connection = sqlite3.connect(f"file:{database_path}?mode=ro", uri=True)
    try:
        result = connection.execute("PRAGMA integrity_check").fetchone()
    except sqlite3.DatabaseError as exc:
        raise BackupError(f"database integrity check failed: {exc}") from exc
    finally:
        connection.close()
    if result is None or result[0] != "ok":
        raise BackupError(f"database integrity check failed: {result!r}")


def _write_manifest(staging: Path, *, schema_revision: str | None) -> dict[str, object]:
    database_path = staging / DATABASE_NAME
    manifest: dict[str, object] = {
        "format_version": MANIFEST_FORMAT_VERSION,
        "application_version": __version__,
        "created_at": datetime.now(UTC).isoformat(),
        "schema_revision": schema_revision,
        "database": {
            "path": DATABASE_NAME,
            "sha256": _sha256(database_path),
            "bytes": database_path.stat().st_size,
        },
        "files": _file_entries(staging / FILES_DIRECTORY),
    }
    manifest_path = staging / MANIFEST_NAME
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest


def create_backup(
    *,
    database_url: str,
    files_root: str | Path,
    backup_root: str | Path,
    retention: int = 7,
) -> Path:
    """Create and verify a point-in-time backup, then prune expired copies."""

    if retention < 1:
        raise BackupError("backup retention must be at least 1")

    database_path = sqlite_path_from_url(database_url)
    if not database_path.is_file():
        raise BackupError(f"database does not exist: {database_path}")
    files_path = Path(files_root)
    backups_path = Path(backup_root)
    backups_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    final_path = backups_path / f"{BACKUP_PREFIX}{timestamp}-{uuid4().hex[:8]}"
    staging = backups_path / f".{final_path.name}.tmp"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)

    try:
        files_before = _file_entries(files_path)
        source = sqlite3.connect(str(database_path))
        destination = sqlite3.connect(staging / DATABASE_NAME)
        try:
            source.backup(destination)
            destination.execute("PRAGMA journal_mode=DELETE")
        finally:
            destination.close()
            source.close()
        for suffix in ("-wal", "-shm"):
            sibling = Path(f"{staging / DATABASE_NAME}{suffix}")
            if sibling.exists():
                sibling.unlink()
        _integrity_check(staging / DATABASE_NAME)

        files_after = _file_entries(files_path)
        if files_before != files_after:
            raise BackupError("file volume changed during backup; retry while file writes are idle")
        if files_path.exists():
            shutil.copytree(files_path, staging / FILES_DIRECTORY, symlinks=True)
        else:
            (staging / FILES_DIRECTORY).mkdir()
        if _file_entries(staging / FILES_DIRECTORY) != files_after:
            raise BackupError(
                "file volume changed while it was being copied; retry while file writes are idle"
            )
        _write_manifest(staging, schema_revision=_schema_revision(staging / DATABASE_NAME))
        verify_backup(staging)
        staging.rename(final_path)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    _prune_backups(backups_path, retention=retention)
    logger.info(
        "backup completed",
        extra={
            "backup": str(final_path),
            "database": str(database_path),
            "retention": retention,
        },
    )
    return final_path


def _prune_backups(backups_path: Path, *, retention: int) -> None:
    candidates = sorted(
        (
            path
            for path in backups_path.iterdir()
            if path.is_dir() and path.name.startswith(BACKUP_PREFIX)
        ),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    for expired in candidates[retention:]:
        shutil.rmtree(expired)
        logger.info("backup pruned", extra={"backup": str(expired)})


def _load_manifest(backup_path: Path) -> dict[str, object]:
    manifest_path = backup_path / MANIFEST_NAME
    if not manifest_path.is_file():
        raise BackupError(f"backup manifest is missing: {manifest_path}")
    try:
        value = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BackupError(f"backup manifest is invalid: {exc}") from exc
    if not isinstance(value, dict) or value.get("format_version") != MANIFEST_FORMAT_VERSION:
        raise BackupError("unsupported backup format")
    return value


def verify_backup(backup_path: str | Path) -> dict[str, object]:
    """Verify the manifest, database checksum, and every file checksum."""

    backup = Path(backup_path)
    manifest = _load_manifest(backup)
    database = manifest.get("database")
    if not isinstance(database, dict):
        raise BackupError("backup database entry is missing")
    database_path = backup / str(database.get("path", DATABASE_NAME))
    if not database_path.is_file():
        raise BackupError("backup database file is missing")
    if _sha256(database_path) != database.get("sha256"):
        raise BackupError("backup database checksum mismatch")
    _integrity_check(database_path)

    files = manifest.get("files")
    if not isinstance(files, list):
        raise BackupError("backup file manifest is invalid")
    expected_paths: set[str] = set()
    for entry in files:
        if not isinstance(entry, dict):
            raise BackupError("backup file entry is invalid")
        relative = entry.get("path")
        if not isinstance(relative, str) or not relative:
            raise BackupError("backup file path is invalid")
        expected_paths.add(relative)
        path = backup / FILES_DIRECTORY / relative
        if not path.is_file() or path.is_symlink():
            raise BackupError(f"backup file is missing or unsafe: {relative}")
        if _sha256(path) != entry.get("sha256"):
            raise BackupError(f"backup file checksum mismatch: {relative}")

    actual_paths = set()
    files_directory = backup / FILES_DIRECTORY
    if files_directory.exists():
        for path in files_directory.rglob("*"):
            if path.is_symlink():
                raise BackupError(f"backup contains an unsafe symbolic link: {path}")
            if path.is_file():
                actual_paths.add(path.relative_to(files_directory).as_posix())
    if actual_paths != expected_paths:
        raise BackupError("backup file list does not match the manifest")
    return manifest


def restore_backup(
    *,
    backup_path: str | Path,
    database_url: str,
    files_root: str | Path,
    force: bool = False,
    allow_schema_mismatch: bool = False,
) -> None:
    """Restore a verified backup into a clean database and file volume."""

    backup = Path(backup_path)
    manifest = verify_backup(backup)
    backup_revision = manifest.get("schema_revision")
    expected_revision = head_revision()
    if backup_revision != expected_revision:
        if not allow_schema_mismatch:
            raise BackupError(
                "backup schema revision "
                f"{backup_revision!r} does not match the packaged revision "
                f"{expected_revision!r}; pass --allow-schema-mismatch to restore it"
            )
        logger.warning(
            "restoring a backup with a mismatched schema revision",
            extra={
                "backup_revision": backup_revision,
                "expected_revision": expected_revision,
            },
        )
    database_path = sqlite_path_from_url(database_url)
    files_path = Path(files_root)
    files_has_entries = files_path.is_dir() and any(files_path.iterdir())
    if not force and (database_path.exists() or files_has_entries):
        raise BackupError("restore destination already exists; pass --force to replace it")

    database_path.parent.mkdir(parents=True, exist_ok=True)
    files_path.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(f"{database_path}{suffix}")
        if candidate.exists():
            candidate.unlink()
    if files_path.exists() and not files_path.is_dir():
        raise BackupError("restore file destination is not a directory")
    files_path.mkdir(parents=True, exist_ok=True)
    for child in files_path.iterdir():
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()

    shutil.copy2(backup / DATABASE_NAME, database_path)
    backed_up_files = backup / FILES_DIRECTORY
    if backed_up_files.exists():
        shutil.copytree(backed_up_files, files_path, symlinks=False, dirs_exist_ok=True)
    _integrity_check(database_path)
    logger.info(
        "backup restored",
        extra={"backup": str(backup), "database": str(database_path), "files": str(files_path)},
    )


def run_sidecar(
    *,
    database_url: str,
    files_root: str | Path,
    backup_root: str | Path,
    retention: int,
    interval_seconds: int,
    heartbeat_path: Path,
    stop_event: Event | None = None,
) -> None:
    """Create backups on an interval and keep a liveness heartbeat."""

    if interval_seconds < 1:
        raise BackupError("backup interval must be at least 1 second")
    stop = stop_event or Event()
    heartbeat_path.parent.mkdir(parents=True, exist_ok=True)
    last_backup = time.monotonic() - interval_seconds
    while not stop.is_set():
        heartbeat_path.write_text(str(time.time()), encoding="utf-8")
        if time.monotonic() - last_backup >= interval_seconds:
            try:
                create_backup(
                    database_url=database_url,
                    files_root=files_root,
                    backup_root=backup_root,
                    retention=retention,
                )
            except Exception:
                logger.exception("scheduled backup failed")
            last_backup = time.monotonic()
        stop.wait(min(HEARTBEAT_INTERVAL_SECONDS, interval_seconds))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OficinaTFE backup and restore")
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_paths(command: argparse.ArgumentParser) -> None:
        command.add_argument("--database-url", default=settings.database_url)
        command.add_argument("--files", default=settings.files_root)
        command.add_argument("--backups", default=settings.backup_root)

    create = subparsers.add_parser("create", help="create and verify a backup")
    add_paths(create)
    create.add_argument("--retention", type=int, default=settings.backup_retention)

    verify = subparsers.add_parser("verify", help="verify a backup")
    verify.add_argument("backup", type=Path)

    restore = subparsers.add_parser("restore", help="restore a verified backup")
    restore.add_argument("backup", type=Path)
    restore.add_argument("--database-url", default=settings.database_url)
    restore.add_argument("--files", default=settings.files_root)
    restore.add_argument("--force", action="store_true")
    restore.add_argument("--allow-schema-mismatch", action="store_true")

    sidecar = subparsers.add_parser("sidecar", help="run scheduled backups")
    add_paths(sidecar)
    sidecar.add_argument("--retention", type=int, default=settings.backup_retention)
    sidecar.add_argument(
        "--interval-seconds",
        type=int,
        default=settings.backup_interval_seconds,
    )
    sidecar.add_argument(
        "--heartbeat",
        type=Path,
        default=Path(settings.runtime_dir) / "backup-heartbeat",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the backup CLI."""

    configure_logging(settings.log_level)
    args = _parser().parse_args(argv)
    if args.command == "create":
        create_backup(
            database_url=args.database_url,
            files_root=args.files,
            backup_root=args.backups,
            retention=args.retention,
        )
        return 0
    if args.command == "verify":
        verify_backup(args.backup)
        return 0
    if args.command == "restore":
        restore_backup(
            backup_path=args.backup,
            database_url=args.database_url,
            files_root=args.files,
            force=args.force,
            allow_schema_mismatch=args.allow_schema_mismatch,
        )
        return 0
    if args.command == "sidecar":
        stop = Event()

        def request_stop(signum: int, frame: FrameType | None) -> None:
            del signum, frame
            logger.info("backup shutdown requested")
            stop.set()

        signal.signal(signal.SIGINT, request_stop)
        signal.signal(signal.SIGTERM, request_stop)
        run_sidecar(
            database_url=args.database_url,
            files_root=args.files,
            backup_root=args.backups,
            retention=args.retention,
            interval_seconds=args.interval_seconds,
            heartbeat_path=args.heartbeat,
            stop_event=stop,
        )
        return 0
    raise BackupError("unknown backup command")


if __name__ == "__main__":
    raise SystemExit(main())
