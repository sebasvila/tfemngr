"""Host-only break-glass recovery for a lone superuser's MFA.

The application normally requires a second authenticated superuser to reset an
account's MFA. This module is the deliberately narrow, audited exception for
the case where the only active superuser has lost the TOTP device. It must only
be reached through a local operator command, never through an HTTP route.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.identity import repository
from backend.modules.identity.models import User, UserSession, UserStatus
from backend.modules.identity.roles import Role
from backend.platform.db import Database
from backend.shared.ids import new_uuid7_str
from backend.shared.time import utc_now


class BreakGlassMfaError(RuntimeError):
    """Raised when break-glass MFA recovery is not applicable."""


@dataclass(frozen=True)
class BreakGlassMfaPlan:
    """Non-secret facts shown before a break-glass reset."""

    user_id: str
    login_id: str
    display_name: str
    status: str
    mfa_enabled: bool
    mfa_secret_present: bool
    mfa_required: bool
    active_sessions: int


@dataclass(frozen=True)
class BreakGlassMfaResult:
    """Result of an executed break-glass reset."""

    plan: BreakGlassMfaPlan
    sessions_revoked: int
    audit_event_id: str


def _target(session: Session, login_id: str) -> User:
    user = repository.get_user_by_login_id(session, login_id)
    if user is None:
        raise BreakGlassMfaError("no account exists for that login ID")
    if user.status != UserStatus.ACTIVE.value:
        raise BreakGlassMfaError("the target account is not active")
    roles = repository.roles_for_user(session, user.id)
    if Role.SUPERUSER not in roles:
        raise BreakGlassMfaError("the target account is not an active superuser")
    if repository.active_superuser_count(session, exclude_user_id=user.id) > 0:
        raise BreakGlassMfaError(
            "another active superuser exists; use the normal superuser MFA reset"
        )
    if not user.mfa_enabled and not user.mfa_secret_encrypted:
        raise BreakGlassMfaError("the target account has no MFA enrolment to reset")
    return user


def _active_session_count(session: Session, user_id: str) -> int:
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


def _plan(session: Session, user: User) -> BreakGlassMfaPlan:
    return BreakGlassMfaPlan(
        user_id=user.id,
        login_id=user.login_id,
        display_name=user.display_name,
        status=user.status,
        mfa_enabled=user.mfa_enabled,
        mfa_secret_present=bool(user.mfa_secret_encrypted),
        mfa_required=user.mfa_required,
        active_sessions=_active_session_count(session, user.id),
    )


def inspect_break_glass_mfa(database: Database, *, login_id: str) -> BreakGlassMfaPlan:
    """Validate a recovery request without changing state."""

    with database.read_session() as session:
        return _plan(session, _target(session, login_id))


def reset_mfa_break_glass(
    database: Database,
    *,
    login_id: str,
    reason: str,
    operator: str | None = None,
) -> BreakGlassMfaResult:
    """Clear a lone superuser's MFA material and revoke all sessions.

    The account keeps its roles, password, ``mfa_required`` flag, and enabled
    status. The next sign-in must enrol a new authenticator.
    """

    clean_reason = reason.strip()
    if not clean_reason:
        raise BreakGlassMfaError("a non-empty incident reason is required")

    with database.write_session() as session:
        user = _target(session, login_id)
        plan = _plan(session, user)
        sessions_revoked = repository.revoke_user_sessions(session, user_id=user.id)
        user.mfa_enabled = False
        user.mfa_secret_encrypted = None
        user.mfa_confirmed_at = None
        user.failed_login_count = 0
        user.locked_until = None
        user.updated_at = utc_now()
        session.flush()

        event = record_audit(
            session,
            action="user.mfa_reset_break_glass",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=None,
            request_id=f"break-glass-mfa:{new_uuid7_str()}",
            before={
                "mfa_enabled": plan.mfa_enabled,
                "mfa_secret_present": plan.mfa_secret_present,
                "mfa_required": plan.mfa_required,
                "active_sessions": plan.active_sessions,
            },
            after={
                "mfa_enabled": False,
                "mfa_secret_present": False,
                "mfa_required": user.mfa_required,
                "sessions_revoked": sessions_revoked,
                "lockout_cleared": True,
                "operator": operator,
                "channel": "local-cli",
            },
            reason=clean_reason,
        )
        session.flush()
        return BreakGlassMfaResult(
            plan=plan,
            sessions_revoked=sessions_revoked,
            audit_event_id=event.id,
        )
