"""Break-glass MFA recovery tests."""

from __future__ import annotations

import json

import pytest
from sqlalchemy import func, select

from backend.cli import mfa_recovery as mfa_recovery_cli
from backend.modules.audit.models import AuditEvent
from backend.modules.identity import repository
from backend.modules.identity.break_glass import (
    BreakGlassMfaError,
    inspect_break_glass_mfa,
    reset_mfa_break_glass,
)
from backend.modules.identity.models import UserSession
from backend.modules.identity.roles import Role
from backend.platform.db import Database
from tests.support import create_account


def _active_sessions(database: Database, user_id: str) -> int:
    with database.read_session() as session:
        return int(
            session.scalar(
                select(func.count())
                .select_from(UserSession)
                .where(
                    UserSession.user_id == user_id,
                    UserSession.revoked_at.is_(None),
                )
            )
            or 0
        )


def test_break_glass_reset_clears_mfa_and_revokes_sessions(
    database: Database,
    superuser_client: tuple[object, dict[str, str], str],
) -> None:
    del superuser_client
    with database.read_session() as session:
        user = repository.get_user_by_login_id(session, "admin")
        assert user is not None
        user_id = user.id
        assert user.mfa_enabled is True
        assert user.mfa_required is True
        assert user.mfa_secret_encrypted is not None

    plan = inspect_break_glass_mfa(database, login_id="ADMIN")
    assert plan.user_id == user_id
    assert plan.active_sessions > 0

    result = reset_mfa_break_glass(
        database,
        login_id="admin",
        reason="INC-2026-001: sole superuser lost the authenticator device",
        operator="test-operator",
    )
    assert result.plan.user_id == user_id
    assert result.sessions_revoked > 0
    assert result.audit_event_id

    with database.read_session() as session:
        user = repository.get_user_by_login_id(session, "admin")
        assert user is not None
        assert user.mfa_enabled is False
        assert user.mfa_secret_encrypted is None
        assert user.mfa_confirmed_at is None
        assert user.mfa_required is True
        assert user.failed_login_count == 0
        assert user.locked_until is None

        event = session.get(AuditEvent, result.audit_event_id)
        assert event is not None
        assert event.action == "user.mfa_reset_break_glass"
        assert event.actor_user_id is None
        assert event.entity_id == user_id
        assert event.reason == "INC-2026-001: sole superuser lost the authenticator device"
        assert json.loads(event.after_json or "{}") == {
            "mfa_enabled": False,
            "mfa_secret_present": False,
            "mfa_required": True,
            "sessions_revoked": result.sessions_revoked,
            "lockout_cleared": True,
            "operator": "test-operator",
            "channel": "local-cli",
        }

    assert _active_sessions(database, user_id) == 0


def test_break_glass_refuses_non_superuser(
    database: Database,
) -> None:
    user_id = create_account(
        database,
        email="clerk-break-glass@example.com",
        password="Break-Glass-Clerk-2026!Aa",
        roles=(Role.CLERK_ADMIN,),
    )
    assert user_id

    with pytest.raises(BreakGlassMfaError, match="not an active superuser"):
        reset_mfa_break_glass(
            database,
            login_id="clerk-break-glass",
            reason="should not be allowed",
        )


def test_break_glass_refuses_when_another_superuser_exists(
    database: Database,
    superuser_client: tuple[object, dict[str, str], str],
) -> None:
    del superuser_client
    create_account(
        database,
        email="second-superuser@example.com",
        password="Second-Superuser-2026!Aa",
        roles=(Role.SUPERUSER,),
    )

    with pytest.raises(BreakGlassMfaError, match="another active superuser exists"):
        reset_mfa_break_glass(
            database,
            login_id="admin",
            reason="should use the normal superuser reset",
        )


def test_cli_dry_run_does_not_change_state(
    monkeypatch: pytest.MonkeyPatch,
    migrated_database_url: str,
    database: Database,
    superuser_client: tuple[object, dict[str, str], str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    del superuser_client
    monkeypatch.setattr(mfa_recovery_cli.settings, "database_url", migrated_database_url)

    assert (
        mfa_recovery_cli.main(
            [
                "--login-id",
                "admin",
                "--reason",
                "INC-2026-001: dry-run check",
                "--dry-run",
            ]
        )
        == 0
    )
    output = capsys.readouterr().out
    assert "DRY RUN" in output
    assert "MFA enabled:       yes" in output

    with database.read_session() as session:
        user = repository.get_user_by_login_id(session, "admin")
        assert user is not None
        assert user.mfa_enabled is True
        assert user.mfa_secret_encrypted is not None


def test_cli_requires_matching_confirmation(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        mfa_recovery_cli.main(
            [
                "--login-id",
                "admin",
                "--reason",
                "INC-2026-001: test confirmation",
            ]
        )
        == 2
    )
    assert "Refusing to change state" in capsys.readouterr().err

    assert (
        mfa_recovery_cli.main(
            [
                "--login-id",
                "admin",
                "--reason",
                "INC-2026-001: test confirmation",
                "--confirm-login-id",
                "someone-else",
            ]
        )
        == 2
    )
    assert "does not match" in capsys.readouterr().err
