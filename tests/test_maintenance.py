"""Retention tests for expired sessions and account tokens."""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select

from backend.modules.identity.models import AuthToken, TokenPurpose, User, UserSession
from backend.modules.identity.retention import prune_auth_retention
from backend.platform.db import Database
from backend.shared.time import utc_now
from tests.support import create_account

PASSWORD = "Retention-2026!Aa"


def test_prune_auth_retention_removes_old_sessions_and_tokens(
    database: Database,
) -> None:
    email = "retention@example.com"
    create_account(database, email=email, password=PASSWORD, roles=())
    now = utc_now()
    old = now - timedelta(days=40)
    fresh = now - timedelta(days=1)
    with database.write_session() as session:
        user = session.scalar(select(User).where(User.login_id == "retention"))
        assert user is not None
        session.add_all(
            [
                UserSession(
                    user_id=user.id,
                    token_hash="old-expired-session",
                    csrf_token="csrf-1",
                    last_seen_at=old,
                    expires_at=old,
                ),
                UserSession(
                    user_id=user.id,
                    token_hash="old-revoked-session",
                    csrf_token="csrf-2",
                    last_seen_at=now,
                    expires_at=now + timedelta(days=1),
                    revoked_at=old,
                ),
                UserSession(
                    user_id=user.id,
                    token_hash="fresh-active-session",
                    csrf_token="csrf-3",
                    last_seen_at=now,
                    expires_at=now + timedelta(days=1),
                ),
                UserSession(
                    user_id=user.id,
                    token_hash="fresh-revoked-session",
                    csrf_token="csrf-4",
                    last_seen_at=now,
                    expires_at=now + timedelta(days=1),
                    revoked_at=fresh,
                ),
                AuthToken(
                    user_id=user.id,
                    purpose=TokenPurpose.PASSWORD_RESET.value,
                    token_hash="old-expired-token",
                    expires_at=old,
                ),
                AuthToken(
                    user_id=user.id,
                    purpose=TokenPurpose.PASSWORD_RESET.value,
                    token_hash="old-used-token",
                    expires_at=now + timedelta(days=1),
                    used_at=old,
                ),
                AuthToken(
                    user_id=user.id,
                    purpose=TokenPurpose.PASSWORD_RESET.value,
                    token_hash="fresh-token",
                    expires_at=now + timedelta(days=1),
                ),
            ]
        )

    summary = prune_auth_retention(
        database,
        session_retention_days=30,
        token_retention_days=30,
        now=now,
    )

    assert summary.sessions == 2
    assert summary.tokens == 2
    assert summary.total == 4
    with database.read_session() as session:
        remaining_sessions = set(session.scalars(select(UserSession.token_hash)).all())
        remaining_tokens = set(session.scalars(select(AuthToken.token_hash)).all())
    assert remaining_sessions == {"fresh-active-session", "fresh-revoked-session"}
    assert remaining_tokens == {"fresh-token"}


def test_prune_auth_retention_rejects_non_positive_windows(database: Database) -> None:
    with pytest.raises(ValueError, match="at least 1"):
        prune_auth_retention(
            database,
            session_retention_days=0,
            token_retention_days=30,
        )
