"""Storage usage, cleanup, integrity verification, and capacity helpers."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.submissions.models import FileObject
from backend.modules.submissions.storage import (
    LocalContentAddressedStorage,
    StoragePort,
)
from backend.platform.db import Database
from backend.shared.domain import SubmissionFileKind
from backend.shared.time import as_utc, utc_now

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CleanupSummary:
    applied: bool
    temp_candidates: int
    orphan_candidates: int
    temp_removed: int
    orphan_removed: int
    temp_total_eligible: int
    orphan_total_eligible: int

    @property
    def total(self) -> int:
        return self.temp_removed + self.orphan_removed


@dataclass(frozen=True)
class IntegrityIssue:
    file_object_id: str
    submission_version_id: str
    file_kind: str
    filename: str
    problem: str


@dataclass(frozen=True)
class IntegrityReport:
    ok: bool
    referenced_objects: int
    issues: list[IntegrityIssue] = field(default_factory=list)
    orphan_keys: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "ok": self.ok,
            "referenced_objects": self.referenced_objects,
            "issues": [
                {
                    "file_object_id": issue.file_object_id,
                    "submission_version_id": issue.submission_version_id,
                    "file_kind": issue.file_kind,
                    "filename": issue.filename,
                    "problem": issue.problem,
                }
                for issue in self.issues
            ],
            "orphan_keys": list(self.orphan_keys),
        }


def _storage(settings: Settings, storage: StoragePort | None) -> StoragePort:
    return storage or LocalContentAddressedStorage(settings.files_root)


def storage_usage(session: Session) -> dict[str, int]:
    """Return retained logical bytes by file kind."""

    usage = {kind.value: 0 for kind in SubmissionFileKind}
    rows = session.execute(
        select(FileObject.file_kind, func.coalesce(func.sum(FileObject.size_bytes), 0)).group_by(
            FileObject.file_kind
        )
    ).all()
    for kind, total in rows:
        usage[str(kind)] = int(total)
    return usage


def usage_for_kind(settings: Settings, kind: SubmissionFileKind) -> int:
    if kind is SubmissionFileKind.MANUSCRIPT:
        return settings.submission_manuscript_budget_bytes
    return settings.submission_auxiliary_budget_bytes


def budget_for_kind(settings: Settings, kind: SubmissionFileKind) -> int:
    return usage_for_kind(settings, kind)


def capacity_warning(settings: Settings, kind: SubmissionFileKind, usage_bytes: int) -> bool:
    budget = budget_for_kind(settings, kind)
    return usage_bytes * 100 >= budget * settings.submission_capacity_warning_percent


def capacity_warnings(settings: Settings, usage: dict[str, int]) -> dict[str, bool]:
    return {
        kind.value: capacity_warning(settings, kind, usage.get(kind.value, 0))
        for kind in SubmissionFileKind
    }


def log_capacity_warnings(settings: Settings, usage: dict[str, int]) -> None:
    for kind in SubmissionFileKind:
        used = usage.get(kind.value, 0)
        if capacity_warning(settings, kind, used):
            logger.warning(
                "submission storage capacity warning",
                extra={
                    "event": "submission_storage_capacity_warning",
                    "kind": kind.value,
                    "usage_bytes": used,
                    "budget_bytes": budget_for_kind(settings, kind),
                    "warning_percent": settings.submission_capacity_warning_percent,
                },
            )


def _referenced_keys(session: Session) -> set[str]:
    return set(session.scalars(select(FileObject.storage_key)).all())


def prune_submission_storage(
    database: Database,
    settings: Settings,
    *,
    storage: StoragePort | None = None,
    now: datetime | None = None,
    apply: bool = True,
    batch_size: int | None = None,
) -> CleanupSummary:
    """Remove expired temp files and unreferenced old objects within a bound."""

    port = _storage(settings, storage)
    current = as_utc(now) if now is not None else utc_now()
    limit = batch_size if batch_size is not None else settings.submission_cleanup_batch_size
    if limit < 1:
        limit = 1
    temp_cutoff = (current - timedelta(minutes=settings.submission_temp_ttl_minutes)).timestamp()
    orphan_cutoff = (
        current - timedelta(minutes=settings.submission_orphan_grace_minutes)
    ).timestamp()
    with database.read_session() as session:
        referenced = _referenced_keys(session)
    temp_entries: list[tuple[float, Path]] = []
    for path in port.iter_temp_files():
        try:
            modified = path.stat().st_mtime
        except OSError:
            continue
        if modified < temp_cutoff:
            temp_entries.append((modified, path))
    temp_entries.sort(key=lambda item: (item[0], item[1].name))
    orphan_entries: list[tuple[float, str]] = []
    for key, path in port.iter_objects():
        if key in referenced:
            continue
        try:
            modified = path.stat().st_mtime
        except OSError:
            continue
        if modified < orphan_cutoff:
            orphan_entries.append((modified, key))
    orphan_entries.sort(key=lambda item: (item[0], item[1]))

    remaining = limit
    selected_temp = temp_entries[:remaining]
    remaining -= len(selected_temp)
    selected_orphans = orphan_entries[:remaining]
    temp_removed = 0
    orphan_removed = 0
    if apply:
        for _, path in selected_temp:
            port.remove_temp(path)
            temp_removed += 1
        for _, key in selected_orphans:
            if port.delete_object(key):
                orphan_removed += 1
    return CleanupSummary(
        applied=apply,
        temp_candidates=len(selected_temp),
        orphan_candidates=len(selected_orphans),
        temp_removed=temp_removed,
        orphan_removed=orphan_removed,
        temp_total_eligible=len(temp_entries),
        orphan_total_eligible=len(orphan_entries),
    )


cleanup_submission_storage = prune_submission_storage


def verify_submission_storage(
    database: Database,
    settings: Settings,
    *,
    storage: StoragePort | None = None,
) -> IntegrityReport:
    """Re-hash every referenced object and report missing/extra/orphan data."""

    port = _storage(settings, storage)
    issues: list[IntegrityIssue] = []
    with database.read_session() as session:
        files = list(session.scalars(select(FileObject)).all())
        referenced = {row.storage_key for row in files}
    for row in files:
        problem = port.reference_problem(
            row.storage_key,
            expected_size=row.size_bytes,
            expected_sha256=row.sha256,
        )
        if problem is not None:
            issues.append(
                IntegrityIssue(
                    file_object_id=row.id,
                    submission_version_id=row.submission_version_id,
                    file_kind=row.file_kind,
                    filename=row.original_filename,
                    problem=problem,
                )
            )
    orphans = sorted(key for key, _path in port.iter_objects() if key not in referenced)
    return IntegrityReport(
        ok=not issues and not orphans,
        referenced_objects=len(files),
        issues=issues,
        orphan_keys=orphans,
    )


def submission_storage_status(
    database: Database,
    settings: Settings,
    *,
    storage: StoragePort | None = None,
) -> dict[str, object]:
    """Return status counters for the files CLI and operational summaries."""

    port = _storage(settings, storage)
    with database.read_session() as session:
        usage = storage_usage(session)
        referenced = _referenced_keys(session)
        file_count = int(session.scalar(select(func.count()).select_from(FileObject)) or 0)
    tmp_count = sum(1 for _path in port.iter_temp_files())
    orphan_count = sum(1 for key, _path in port.iter_objects() if key not in referenced)
    warnings = capacity_warnings(settings, usage)
    budgets = {kind.value: budget_for_kind(settings, kind) for kind in SubmissionFileKind}
    return {
        "usage_bytes": usage,
        "budget_bytes": budgets,
        "warning": warnings,
        "temp_files": tmp_count,
        "unreferenced_objects": orphan_count,
        "file_objects": file_count,
    }


__all__ = [
    "CleanupSummary",
    "IntegrityIssue",
    "IntegrityReport",
    "budget_for_kind",
    "capacity_warning",
    "capacity_warnings",
    "cleanup_submission_storage",
    "log_capacity_warnings",
    "prune_submission_storage",
    "storage_usage",
    "submission_storage_status",
    "verify_submission_storage",
]
