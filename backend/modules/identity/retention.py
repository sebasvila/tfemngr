"""Retention for expired authentication sessions and single-use tokens."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, cast

from sqlalchemy import CursorResult, and_, delete, or_
from sqlalchemy.orm import Session

from backend.modules.identity.models import AuthToken, UserSession
from backend.platform.db import Database
from backend.shared.time import utc_now


@dataclass(frozen=True)
class RetentionSummary:
    """Number of expired authentication records removed."""

    sessions: int
    tokens: int

    @property
    def total(self) -> int:
        return self.sessions + self.tokens


def _cutoff(now: datetime, retention_days: int) -> datetime:
    if retention_days < 1:
        raise ValueError("retention days must be at least 1")
    return now - timedelta(days=retention_days)


def prune_sessions(session: Session, *, cutoff: datetime) -> int:
    """Delete sessions that expired or were revoked before the cutoff."""

    result = cast(
        CursorResult[Any],
        session.execute(
            delete(UserSession).where(
                or_(
                    UserSession.expires_at < cutoff,
                    and_(
                        UserSession.revoked_at.is_not(None),
                        UserSession.revoked_at < cutoff,
                    ),
                )
            )
        ),
    )
    return int(result.rowcount or 0)


def prune_tokens(session: Session, *, cutoff: datetime) -> int:
    """Delete tokens that expired or were used before the cutoff."""

    result = cast(
        CursorResult[Any],
        session.execute(
            delete(AuthToken).where(
                or_(
                    AuthToken.expires_at < cutoff,
                    and_(
                        AuthToken.used_at.is_not(None),
                        AuthToken.used_at < cutoff,
                    ),
                )
            )
        ),
    )
    return int(result.rowcount or 0)


def prune_auth_retention(
    database: Database,
    *,
    session_retention_days: int,
    token_retention_days: int,
    now: datetime | None = None,
) -> RetentionSummary:
    """Prune expired authentication records in one write transaction."""

    current = now or utc_now()
    session_cutoff = _cutoff(current, session_retention_days)
    token_cutoff = _cutoff(current, token_retention_days)
    with database.write_session() as session:
        sessions = prune_sessions(session, cutoff=session_cutoff)
        tokens = prune_tokens(session, cutoff=token_cutoff)
    return RetentionSummary(sessions=sessions, tokens=tokens)
