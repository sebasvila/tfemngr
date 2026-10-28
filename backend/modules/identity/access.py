"""Scheduled account-access lifecycle transitions."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity import repository
from backend.modules.identity.models import User, UserStatus
from backend.platform.db import Database
from backend.shared.time import as_utc, utc_now


def student_access_expiry(
    closure_at: datetime,
    *,
    settings: Settings,
) -> datetime:
    """Return the configured account-access expiry from a TFE closure date."""

    return closure_at + timedelta(days=settings.student_access_grace_days)


def disable_expired_accounts(database: Database, *, now: datetime | None = None) -> int:
    """Disable accounts whose TFE access-expiry date has passed.

    The TFE lifecycle is a later-phase feature; this function is the worker-side
    enforcement point and is safe to run when no expiry dates are set.
    """

    current = now or utc_now()
    disabled = 0
    with database.write_session() as session:
        users = list(
            session.scalars(
                select(User).where(
                    User.access_expires_at.is_not(None),
                    User.access_expires_at <= current,
                    User.status != UserStatus.DISABLED.value,
                )
            ).all()
        )
        for user in users:
            user.status = UserStatus.DISABLED.value
            user.disabled_reason = "TFE_ENDED"
            user.disabled_at = current
            user.updated_at = current
            repository.revoke_user_sessions(session, user_id=user.id, now=current)
            record_audit(
                session,
                action="user.access_expired",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=None,
                after={
                    "reason": "TFE_ENDED",
                    "access_expires_at": as_utc(user.access_expires_at).isoformat()
                    if user.access_expires_at
                    else None,
                },
            )
            disabled += 1
        session.flush()
    return disabled
