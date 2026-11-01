"""Shared account-provisioning and password-reset helpers."""

from __future__ import annotations

import re
import secrets
import string
from collections.abc import Mapping
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.identity import repository
from backend.modules.identity.models import (
    AuthToken,
    RoleAssignment,
    TokenPurpose,
    User,
    UserLocale,
    UserStatus,
)
from backend.modules.identity.roles import ROLE_PROFILE_TYPE, Role
from backend.modules.identity.tokens import new_token, token_digest
from backend.modules.notifications.contracts import EmailLocale
from backend.modules.notifications.templates import (
    PASSWORD_RESET_TEMPLATE_KEY,
    PASSWORD_RESET_TEMPLATE_VERSION,
)
from backend.modules.people.models import Person
from backend.shared.time import utc_now


def _login_base(email: str, person_id: str | None = None) -> str:
    local = email.strip().lower().split("@", 1)[0]
    cleaned = re.sub(r"[^a-z0-9._-]+", "-", local).strip("-._")
    if not cleaned:
        suffix = (person_id or "account")[:8]
        cleaned = f"user-{suffix}"
    return cleaned[:110]


def unique_login_id(
    session: Session,
    *,
    email: str,
    person_id: str | None = None,
    preferred: str | None = None,
) -> str:
    """Return a stable, unique corporate login ID for an account."""

    base = repository.normalize_login_id(preferred) if preferred else _login_base(email, person_id)
    base = re.sub(r"[^a-z0-9._-]+", "-", base).strip("-._") or _login_base(email, person_id)
    candidate = base[:120]
    suffix = 2
    while repository.get_user_by_login_id(session, candidate) is not None:
        tail = f"-{suffix}"
        candidate = f"{base[: 120 - len(tail)]}{tail}"
        suffix += 1
    return candidate


def ensure_roles(
    session: Session,
    *,
    user: User,
    grants: Mapping[Role, set[str] | frozenset[str]],
    actor_user_id: str | None,
) -> None:
    """Add missing roles without removing roles already held by the account."""

    existing = repository.stored_roles_for_user(session, user.id)
    for role, scopes in grants.items():
        if role in existing:
            continue
        profile_type = ROLE_PROFILE_TYPE.get(role)
        if profile_type is None:
            raise ValueError(f"{role.value} is an effective baseline role and cannot be stored")
        assignment = RoleAssignment(
            user_id=user.id,
            profile_type=profile_type,
            role=role.value,
            granted_by_id=actor_user_id,
        )
        session.add(assignment)
        session.flush()
        for degree_id in sorted(scopes):
            from backend.modules.identity.models import RoleAssignmentScope

            session.add(
                RoleAssignmentScope(
                    assignment_id=assignment.id,
                    degree_id=degree_id,
                )
            )


def issue_password_reset_token(
    session: Session,
    *,
    settings: Settings,
    user: User,
    request_id: str | None = None,
    first_login: bool = False,
) -> str:
    """Create a single-use password link and enqueue its email."""

    raw_token = new_token()
    digest = token_digest(raw_token)
    now = utc_now()
    repository.expire_unused_tokens(
        session,
        user_id=user.id,
        purpose=TokenPurpose.PASSWORD_RESET.value,
        now=now,
    )
    session.add(
        AuthToken(
            user_id=user.id,
            purpose=TokenPurpose.PASSWORD_RESET.value,
            token_hash=digest,
            created_by_id=None,
            created_at=now,
            expires_at=now + timedelta(minutes=settings.password_reset_token_minutes),
        )
    )
    session.flush()

    locale = EmailLocale.CA
    if user.locale in {item.value for item in EmailLocale}:
        locale = EmailLocale(user.locale)
    reset_url = f"{settings.public_base_url.rstrip('/')}/reset-password?token={raw_token}"
    # Local import avoids a module cycle: notifications.service imports the
    # identity Actor and RequestContext.
    from backend.modules.notifications.service import enqueue_email_in_transaction

    enqueue_email_in_transaction(
        session,
        recipient=user.email,
        locale=locale,
        template_key=PASSWORD_RESET_TEMPLATE_KEY,
        template_version=PASSWORD_RESET_TEMPLATE_VERSION,
        variables={
            "recipient": user.email,
            "reset_url": reset_url,
            "expires_minutes": str(settings.password_reset_token_minutes),
            "first_login": "true" if first_login else "false",
        },
        dedupe_key=f"password-reset:{user.id}:{digest}",
        max_attempts=settings.outbox_max_attempts,
        request_id=request_id,
    )
    return raw_token


def provision_person_account(
    session: Session,
    *,
    person: Person,
    settings: Settings,
    grants: Mapping[Role, set[str] | frozenset[str]],
    actor_user_id: str | None,
    request_id: str | None,
    preferred_login_id: str | None = None,
    send_email: bool = True,
) -> tuple[User, bool]:
    """Ensure a person has an enabled first-login-pending account.

    Returns the account and whether it was newly created. Existing accounts
    keep their credentials and receive only missing workspace roles.
    """

    if person.account is not None:
        ensure_roles(
            session,
            user=person.account,
            grants=grants,
            actor_user_id=actor_user_id,
        )
        return person.account, False
    if person.external_person is not None:
        raise ValueError("An external person cannot have an account.")
    if not person.email:
        raise ValueError("An account requires a corporate email address.")

    login_id = unique_login_id(
        session,
        email=person.email,
        person_id=person.id,
        preferred=preferred_login_id,
    )
    user = User(
        person_id=person.id,
        login_id=login_id,
        locale=UserLocale.CA.value,
        status=UserStatus.PENDING_FIRST_LOGIN.value,
        password_hash=None,
        must_change_password=False,
        mfa_enabled=False,
    )
    session.add(user)
    session.flush()
    ensure_roles(
        session,
        user=user,
        grants=grants,
        actor_user_id=actor_user_id,
    )
    person.account = user
    if send_email:
        issue_password_reset_token(
            session,
            settings=settings,
            user=user,
            request_id=request_id,
            first_login=True,
        )
    return user, True


def generate_temporary_password(length: int = 16) -> str:
    """Generate a temporary password that satisfies the default policy."""

    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    while True:
        value = "".join(secrets.choice(alphabet) for _ in range(max(16, length)))
        if (
            any(char.islower() for char in value)
            and any(char.isupper() for char in value)
            and any(char.isdigit() for char in value)
            and any(not char.isalnum() for char in value)
        ):
            return value


def account_state(user: User | None) -> str:
    """Return the user-facing account state for a directory row."""

    if user is None:
        return "NO_ACCOUNT"
    if user.status == UserStatus.DISABLED.value:
        return "DISABLED"
    if user.status == UserStatus.PENDING_FIRST_LOGIN.value or not user.password_hash:
        return "FIRST_LOGIN_PENDING"
    if user.must_change_password:
        return "PASSWORD_CHANGE_REQUIRED"
    return "ACTIVE"


def login_id_exists(session: Session, value: str) -> bool:
    return (
        session.scalar(select(User.id).where(User.login_id == repository.normalize_login_id(value)))
        is not None
    )
