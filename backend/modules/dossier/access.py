"""Central append-only sensitive access recording for P3.2/P3.3/P3.4."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from backend.modules.dossier.models import SubmissionAccessLog
from backend.shared.domain import (
    SubmissionAccessKind,
    SubmissionAccessRoleScope,
    SubmissionVersionStatus,
)
from backend.shared.time import as_utc, utc_now


def _value(value: object) -> str:
    return str(getattr(value, "value", value))


def record_submission_access(
    session: Session,
    *,
    actor_user_id: str | None,
    attempt_id: str,
    submission_id: str,
    submission_version_id: str,
    access_kind: SubmissionAccessKind | str,
    role_scope: SubmissionAccessRoleScope | str,
    version_status: SubmissionVersionStatus | str,
    request_id: str | None = None,
    ip_address: str | None = None,
    occurred_at: datetime | None = None,
    file_object_id: str | None = None,
    access_grant_id: str | None = None,
) -> SubmissionAccessLog:
    """Append one access-log row inside the caller's short write transaction."""

    row = SubmissionAccessLog(
        occurred_at=as_utc(occurred_at) if occurred_at is not None else utc_now(),
        actor_user_id=actor_user_id,
        attempt_id=attempt_id,
        submission_id=submission_id,
        submission_version_id=submission_version_id,
        file_object_id=file_object_id,
        access_grant_id=access_grant_id,
        access_kind=_value(access_kind),
        role_scope=_value(role_scope),
        version_status=_value(version_status),
        request_id=request_id,
        ip_address=ip_address,
    )
    session.add(row)
    return row


__all__ = ["record_submission_access"]
