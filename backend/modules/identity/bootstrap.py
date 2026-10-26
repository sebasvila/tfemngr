"""One-time superuser bootstrap."""

from __future__ import annotations

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity import repository
from backend.modules.identity.models import RoleAssignment, User, UserStatus
from backend.modules.identity.passwords import hash_password, validate_password
from backend.modules.identity.roles import Role
from backend.modules.identity.schemas import UserRead
from backend.modules.identity.service import RequestContext, user_read
from backend.platform.db import Database
from backend.shared.time import utc_now


class BootstrapError(RuntimeError):
    """Raised when bootstrap cannot create the first superuser."""


_EMAIL_ADAPTER = TypeAdapter(EmailStr)


def bootstrap_superuser(
    database: Database,
    settings: Settings,
    *,
    email: str,
    display_name: str,
    password: str,
    context: RequestContext | None = None,
) -> UserRead:
    """Create the first active superuser and require a password/MFA change.

    Bootstrap refuses to run after any superuser role has ever been assigned.
    That keeps the one-time path from becoming a hidden second administrator
    route in production.
    """

    try:
        normalized_email = repository.normalize_email(str(_EMAIL_ADAPTER.validate_python(email)))
    except ValidationError as exc:
        raise BootstrapError("a valid email address is required") from exc
    clean_name = display_name.strip()
    if not clean_name:
        raise BootstrapError("display name is required")
    if len(clean_name) > 200:
        raise BootstrapError("display name must be at most 200 characters")
    validate_password(password, settings=settings)
    password_hash = hash_password(password)
    now = utc_now()
    request_context = context or RequestContext()

    with database.write_session() as db_session:
        existing_superuser = db_session.scalar(
            select(RoleAssignment.id).where(RoleAssignment.role == Role.SUPERUSER.value).limit(1)
        )
        if existing_superuser is not None:
            raise BootstrapError("a superuser already exists; use the administration screens")
        if repository.get_user_by_email(db_session, normalized_email) is not None:
            raise BootstrapError("an account with this email address already exists")

        user = User(
            email=normalized_email,
            display_name=clean_name,
            status=UserStatus.ACTIVE.value,
            password_hash=password_hash,
            password_updated_at=now,
            must_change_password=True,
        )
        db_session.add(user)
        db_session.flush()
        db_session.add(
            RoleAssignment(
                user_id=user.id,
                role=Role.SUPERUSER.value,
                granted_by_id=user.id,
            )
        )
        record_audit(
            db_session,
            action="user.bootstrap",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=None,
            request_id=request_context.request_id,
            ip_address=request_context.ip_address,
            after={
                "email": user.email,
                "display_name": user.display_name,
                "status": user.status,
                "roles": [Role.SUPERUSER.value],
            },
        )
        return user_read(user, {Role.SUPERUSER})
