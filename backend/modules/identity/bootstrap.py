"""One-time superuser bootstrap."""

from __future__ import annotations

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity import repository
from backend.modules.identity.context import RequestContext
from backend.modules.identity.models import RoleAssignment, User, UserStatus
from backend.modules.identity.passwords import hash_password, validate_password
from backend.modules.identity.roles import Role
from backend.modules.identity.schemas import UserRead
from backend.modules.identity.service import user_read
from backend.modules.people.models import Person, Staff
from backend.platform.db import Database
from backend.shared.domain import RecordStatus
from backend.shared.text_limits import CODE_MAX_CHARS, REFERENCE_MAX_CHARS
from backend.shared.time import utc_now


class BootstrapError(RuntimeError):
    """Raised when bootstrap cannot create the first superuser."""


_EMAIL_ADAPTER = TypeAdapter(EmailStr)


def bootstrap_superuser(
    database: Database,
    settings: Settings,
    *,
    login_id: str,
    email: str,
    first_name: str,
    last_name: str,
    password: str,
    id_card_number: str | None = None,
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
    normalized_login = repository.normalize_login_id(login_id)
    if not normalized_login:
        raise BootstrapError("a corporate user ID is required")
    if len(normalized_login) > REFERENCE_MAX_CHARS:
        raise BootstrapError(f"corporate user ID must be at most {REFERENCE_MAX_CHARS} characters")
    clean_first = " ".join(first_name.split())
    clean_last = " ".join(last_name.split())
    if not clean_first or not clean_last:
        raise BootstrapError("first name and surname are required")
    if len(clean_first) > CODE_MAX_CHARS or len(clean_last) > CODE_MAX_CHARS:
        raise BootstrapError(
            f"first name and surname must be at most {CODE_MAX_CHARS} characters each"
        )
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
        if repository.get_user_by_login_id(db_session, normalized_login) is not None:
            raise BootstrapError("an account with this user ID already exists")
        if repository.get_user_by_email(db_session, normalized_email) is not None:
            raise BootstrapError("an account with this email address already exists")

        person = Person(
            first_name=clean_first,
            last_name=clean_last,
            email=normalized_email,
            id_card_number=id_card_number.strip() if id_card_number else None,
        )
        db_session.add(person)
        db_session.flush()
        db_session.add(
            Staff(
                person_id=person.id,
                status=RecordStatus.ACTIVE.value,
            )
        )
        db_session.flush()
        user = User(
            person_id=person.id,
            login_id=normalized_login,
            status=UserStatus.ACTIVE.value,
            password_hash=password_hash,
            password_updated_at=now,
            must_change_password=True,
            mfa_required=True,
        )
        db_session.add(user)
        db_session.flush()
        db_session.add(
            RoleAssignment(
                user_id=user.id,
                profile_type="STAFF",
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
                "login_id": user.login_id,
                "person_id": person.id,
                "email": user.email,
                "first_name": person.first_name,
                "last_name": person.last_name,
                "status": user.status,
                "roles": [Role.SUPERUSER.value],
            },
        )
        return user_read(
            user,
            {Role.CLERK_PLAIN, Role.SUPERUSER},
            {},
            mfa_required=True,
        )
