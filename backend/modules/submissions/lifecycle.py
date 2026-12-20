"""Submission lifecycle helpers and P3.2/P3.3/P3.4 interfaces."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from backend.modules.audit.service import record_audit
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.shared.domain import SubmissionFileKind, SubmissionStatus, SubmissionVersionStatus
from backend.shared.time import as_utc


class SubmissionLifecycleError(Exception):
    """A domain validation failure in submission lifecycle helpers."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class SubmissionLifecycleHook:
    """No-op transactional upload hook boundary; P3.4 installs notifications."""

    def on_version_uploaded(
        self,
        session: Session,
        version: SubmissionVersion,
        previous_version_id: str | None,
        actor_user_id: str | None,
        at: datetime,
    ) -> None:
        del session, version, previous_version_id, actor_user_id, at
        return None


def get_submission_for_attempt(session: Session, attempt_id: str) -> Submission | None:
    return session.scalar(select(Submission).where(Submission.attempt_id == attempt_id))


def get_active_version(session: Session, submission_id: str) -> SubmissionVersion | None:
    return session.scalar(
        select(SubmissionVersion).where(
            SubmissionVersion.submission_id == submission_id,
            SubmissionVersion.status == SubmissionVersionStatus.ACTIVE.value,
        )
    )


def get_approved_version(session: Session, submission_id: str) -> SubmissionVersion | None:
    return session.scalar(
        select(SubmissionVersion).where(
            SubmissionVersion.submission_id == submission_id,
            SubmissionVersion.status == SubmissionVersionStatus.ACTIVE.value,
            SubmissionVersion.approved_at.is_not(None),
        )
    )


def get_version_files(
    session: Session,
    version_id: str,
) -> dict[SubmissionFileKind, FileObject]:
    rows = list(
        session.scalars(
            select(FileObject).where(FileObject.submission_version_id == version_id)
        ).all()
    )
    return {SubmissionFileKind(row.file_kind): row for row in rows}


def _flush(session: Session) -> None:
    try:
        session.flush()
    except StaleDataError as exc:
        raise SubmissionLifecycleError(
            "SUBMISSION_LOCKED",
            "The submission was locked or changed by another transaction.",
        ) from exc


def lock_submission_for_approval(
    session: Session,
    *,
    attempt_id: str,
    version_id: str,
    at: datetime,
    actor_user_id: str | None,
) -> Submission:
    """Freeze the active version and lock the submission for approval."""

    submission = get_submission_for_attempt(session, attempt_id)
    if submission is None:
        raise SubmissionLifecycleError(
            "SUBMISSION_VALIDATION_FAILED",
            "The attempt has no submission to lock.",
        )
    if submission.status == SubmissionStatus.LOCKED.value:
        raise SubmissionLifecycleError("SUBMISSION_LOCKED", "The submission is already locked.")
    version = session.get(SubmissionVersion, version_id)
    if (
        version is None
        or version.submission_id != submission.id
        or version.status != SubmissionVersionStatus.ACTIVE.value
    ):
        raise SubmissionLifecycleError(
            "SUBMISSION_VALIDATION_FAILED",
            "Only the active version of the submission can be locked.",
        )
    if version.approved_at is not None:
        raise SubmissionLifecycleError("SUBMISSION_LOCKED", "The submission is already locked.")
    locked_at = as_utc(at)
    before = {"status": submission.status}
    submission.status = SubmissionStatus.LOCKED.value
    submission.locked_at = locked_at
    submission.locked_by_user_id = actor_user_id
    version.approved_at = locked_at
    record_audit(
        session,
        action="submission.locked",
        entity_type="submission",
        entity_id=submission.id,
        actor_user_id=actor_user_id,
        before=before,
        after={
            "status": submission.status,
            "attempt_id": attempt_id,
            "version_id": version_id,
            "version_number": version.version_number,
            "locked_at": locked_at,
        },
    )
    _flush(session)
    return submission


__all__ = [
    "SubmissionLifecycleError",
    "SubmissionLifecycleHook",
    "get_active_version",
    "get_approved_version",
    "get_submission_for_attempt",
    "get_version_files",
    "lock_submission_for_approval",
]
