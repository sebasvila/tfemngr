"""Small persistence helpers for identity use cases."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast

from sqlalchemy import func, or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from backend.modules.identity.models import (
    AuthToken,
    RoleAssignment,
    RoleAssignmentScope,
    User,
    UserSession,
    UserStatus,
)
from backend.modules.identity.roles import (
    OPTIONAL_ROLES,
    PROFILE_BASELINE_ROLES,
    ROLE_PROFILE_TYPE,
    Role,
)
from backend.modules.people.models import Person, Staff, Student, Teacher
from backend.shared.domain import ProfileKind, RecordStatus
from backend.shared.time import utc_now


def normalize_email(email: str) -> str:
    """Normalize an email address to the stored canonical form."""

    return email.strip().lower()


def normalize_login_id(login_id: str) -> str:
    """Normalize the external corporate login identifier."""

    return login_id.strip().lower()


def get_user(session: Session, user_id: str) -> User | None:
    return session.get(User, user_id)


def get_user_by_login_id(session: Session, login_id: str) -> User | None:
    return session.scalar(select(User).where(User.login_id == normalize_login_id(login_id)))


def get_user_by_email(session: Session, email: str) -> User | None:
    return session.scalar(
        select(User)
        .join(Person, Person.id == User.person_id)
        .where(Person.email == normalize_email(email))
    )


def profile_statuses_for_users(
    session: Session, user_ids: list[str]
) -> dict[str, dict[ProfileKind, str]]:
    """Return all profiles and their status for the requested accounts."""

    if not user_ids:
        return {}
    rows = session.execute(
        select(
            User.id,
            Staff.status,
            Teacher.status,
            Student.status,
        )
        .select_from(User)
        .outerjoin(Staff, Staff.person_id == User.person_id)
        .outerjoin(Teacher, Teacher.person_id == User.person_id)
        .outerjoin(Student, Student.person_id == User.person_id)
        .where(User.id.in_(user_ids))
    ).all()
    grouped: dict[str, dict[ProfileKind, str]] = defaultdict(dict)
    for user_id, staff_status, teacher_status, student_status in rows:
        if staff_status is not None:
            grouped[user_id][ProfileKind.STAFF] = staff_status
        if teacher_status is not None:
            grouped[user_id][ProfileKind.TEACHER] = teacher_status
        if student_status is not None:
            grouped[user_id][ProfileKind.STUDENT] = student_status
    return grouped


def active_profile_kinds(
    profiles: Mapping[ProfileKind, str],
) -> set[ProfileKind]:
    return {kind for kind, status in profiles.items() if status == RecordStatus.ACTIVE.value}


def has_active_internal_profile(session: Session, user_id: str) -> bool:
    statuses = profile_statuses_for_users(session, [user_id]).get(user_id, {})
    return any(
        status == RecordStatus.ACTIVE.value
        for kind, status in statuses.items()
        if kind in {ProfileKind.STAFF, ProfileKind.TEACHER, ProfileKind.STUDENT}
    )


@dataclass(frozen=True)
class EffectiveAccess:
    """Effective roles and degree scopes for one account."""

    roles: frozenset[Role]
    scopes: Mapping[Role, frozenset[str]]


def access_for_user(session: Session, user_id: str) -> EffectiveAccess:
    """Return the effective access projection for one account."""

    return access_for_users(session, [user_id]).get(
        user_id,
        EffectiveAccess(roles=frozenset(), scopes={}),
    )


def access_for_users(session: Session, user_ids: list[str]) -> dict[str, EffectiveAccess]:
    """Return roles and scopes without repeating the profile-status query."""

    if not user_ids:
        return {}
    profiles = profile_statuses_for_users(session, user_ids)
    roles: dict[str, set[Role]] = defaultdict(set)
    scopes: dict[str, dict[Role, set[str]]] = defaultdict(lambda: defaultdict(set))
    for user_id, statuses in profiles.items():
        for kind in active_profile_kinds(statuses):
            baseline = PROFILE_BASELINE_ROLES.get(kind.value)
            if baseline is not None:
                roles[user_id].add(baseline)
    rows = session.execute(
        select(
            RoleAssignment.user_id,
            RoleAssignment.role,
            RoleAssignment.profile_type,
            RoleAssignmentScope.degree_id,
        )
        .outerjoin(
            RoleAssignmentScope,
            RoleAssignmentScope.assignment_id == RoleAssignment.id,
        )
        .where(RoleAssignment.user_id.in_(user_ids))
    ).all()
    for user_id, role_value, profile_type, degree_id in rows:
        role = Role(role_value)
        if role not in OPTIONAL_ROLES:
            continue
        try:
            kind = ProfileKind(profile_type)
        except ValueError:
            continue
        if profiles.get(user_id, {}).get(kind) != RecordStatus.ACTIVE.value:
            continue
        if ROLE_PROFILE_TYPE.get(role) != kind.value:
            continue
        roles[user_id].add(role)
        if degree_id is not None:
            scopes[user_id][role].add(degree_id)
    return {
        user_id: EffectiveAccess(
            roles=frozenset(roles.get(user_id, set())),
            scopes={role: frozenset(values) for role, values in scopes.get(user_id, {}).items()},
        )
        for user_id in profiles
    }


def roles_for_user(session: Session, user_id: str) -> set[Role]:
    """Return effective roles for an account."""

    return set(access_for_user(session, user_id).roles)


def roles_for_users(session: Session, user_ids: list[str]) -> dict[str, set[Role]]:
    """Return effective roles: active profile baselines plus active optional roles."""

    return {
        user_id: set(access.roles)
        for user_id, access in access_for_users(session, user_ids).items()
    }


def stored_roles_for_user(session: Session, user_id: str) -> set[Role]:
    """Return stored optional role assignments."""

    values = session.scalars(
        select(RoleAssignment.role).where(RoleAssignment.user_id == user_id)
    ).all()
    return {Role(value) for value in values}


def user_ids_with_roles(session: Session, roles: set[Role] | frozenset[Role]) -> list[str]:
    if not roles:
        return []
    # Baseline roles are not stored, so candidate discovery must include every
    # account and filter by the effective projection.
    candidate_ids = list(session.scalars(select(User.id)).all())
    effective = roles_for_users(session, candidate_ids)
    return [user_id for user_id in candidate_ids if effective.get(user_id, set()) & roles]


def _role_profile_type(role: Role) -> str:
    profile_type = ROLE_PROFILE_TYPE.get(role)
    if profile_type is None:
        raise ValueError(f"{role.value} is an effective baseline role and cannot be stored")
    return profile_type


def scopes_for_user(session: Session, user_id: str) -> dict[Role, frozenset[str]]:
    return scopes_for_users(session, [user_id]).get(user_id, {})


def scopes_for_users(
    session: Session, user_ids: list[str]
) -> dict[str, dict[Role, frozenset[str]]]:
    """Return effective degree scopes for optional roles."""

    return {
        user_id: dict(access.scopes)
        for user_id, access in access_for_users(session, user_ids).items()
        if access.scopes
    }


def delete_roles_for_profile(
    session: Session,
    *,
    user_id: str,
    profile_type: str,
) -> dict[Role, frozenset[str]]:
    """Delete all optional role assignments attached to one profile.

    Returns the removed role grants for the audit event. Disabling a profile is
    intentionally destructive for optional responsibilities: the roles are not
    retained for restoration when the profile is re-enabled.
    """

    assignments = list(
        session.scalars(
            select(RoleAssignment).where(
                RoleAssignment.user_id == user_id,
                RoleAssignment.profile_type == profile_type,
            )
        ).all()
    )
    removed: dict[Role, set[str]] = defaultdict(set)
    for assignment in assignments:
        role = Role(assignment.role)
        scopes = removed[role]
        for scope in assignment.scopes:
            scopes.add(scope.degree_id)
        session.delete(assignment)
    session.flush()
    return {role: frozenset(scopes) for role, scopes in removed.items()}


def set_roles(
    session: Session,
    *,
    user_id: str,
    grants: Mapping[Role, set[str] | frozenset[str]],
    actor_user_id: str | None,
) -> None:
    existing = list(
        session.scalars(select(RoleAssignment).where(RoleAssignment.user_id == user_id)).all()
    )
    for assignment in existing:
        session.delete(assignment)
    session.flush()
    for role in sorted(grants):
        assignment = RoleAssignment(
            user_id=user_id,
            profile_type=_role_profile_type(role),
            role=role.value,
            granted_by_id=actor_user_id,
        )
        session.add(assignment)
        session.flush()
        for degree_id in sorted(grants[role]):
            session.add(
                RoleAssignmentScope(
                    assignment_id=assignment.id,
                    degree_id=degree_id,
                )
            )


def active_superuser_count(session: Session, *, exclude_user_id: str | None = None) -> int:
    statement = (
        select(func.count(func.distinct(User.id)))
        .select_from(User)
        .join(Staff, Staff.person_id == User.person_id)
        .join(RoleAssignment, RoleAssignment.user_id == User.id)
        .where(
            User.status == UserStatus.ACTIVE.value,
            Staff.status == RecordStatus.ACTIVE.value,
            RoleAssignment.role == Role.SUPERUSER.value,
            RoleAssignment.profile_type == ProfileKind.STAFF.value,
        )
    )
    if exclude_user_id is not None:
        statement = statement.where(User.id != exclude_user_id)
    return int(session.scalar(statement) or 0)


def active_superuser_ids(session: Session) -> set[str]:
    """Return the users that currently count as active superusers."""

    statement = (
        select(User.id)
        .select_from(User)
        .join(Staff, Staff.person_id == User.person_id)
        .join(RoleAssignment, RoleAssignment.user_id == User.id)
        .where(
            User.status == UserStatus.ACTIVE.value,
            Staff.status == RecordStatus.ACTIVE.value,
            RoleAssignment.role == Role.SUPERUSER.value,
            RoleAssignment.profile_type == ProfileKind.STAFF.value,
        )
    )
    return set(session.scalars(statement).all())


def has_active_superuser(session: Session) -> bool:
    return active_superuser_count(session) > 0


def get_session_by_token_hash(session: Session, token_hash: str) -> UserSession | None:
    return session.scalar(
        select(UserSession).where(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None),
        )
    )


def revoke_session(session: Session, value: UserSession, *, now: datetime | None = None) -> None:
    value.revoked_at = now or utc_now()


def revoke_user_sessions(
    session: Session,
    *,
    user_id: str,
    except_session_id: str | None = None,
    now: datetime | None = None,
) -> int:
    statement = update(UserSession).where(
        UserSession.user_id == user_id,
        UserSession.revoked_at.is_(None),
    )
    if except_session_id is not None:
        statement = statement.where(UserSession.id != except_session_id)
    result = cast(
        CursorResult[Any],
        session.execute(statement.values(revoked_at=now or utc_now())),
    )
    return int(result.rowcount or 0)


def touch_session(
    session: Session,
    *,
    session_id: str,
    now: datetime,
    stale_before: datetime | None = None,
) -> bool:
    """Update last-seen time in one statement, optionally only when stale."""

    statement = update(UserSession).where(
        UserSession.id == session_id,
        UserSession.revoked_at.is_(None),
    )
    if stale_before is not None:
        statement = statement.where(UserSession.last_seen_at <= stale_before)
    result = cast(
        CursorResult[Any],
        session.execute(statement.values(last_seen_at=now)),
    )
    return bool(result.rowcount)


def revoke_session_by_id(
    session: Session,
    *,
    session_id: str,
    now: datetime,
) -> bool:
    """Revoke one session without loading it into the ORM."""

    result = cast(
        CursorResult[Any],
        session.execute(
            update(UserSession)
            .where(
                UserSession.id == session_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        ),
    )
    return bool(result.rowcount)


def get_auth_token(session: Session, token_hash: str) -> AuthToken | None:
    return session.scalar(
        select(AuthToken).where(
            AuthToken.token_hash == token_hash,
            AuthToken.used_at.is_(None),
        )
    )


def expire_unused_tokens(
    session: Session,
    *,
    user_id: str,
    purpose: str,
    now: datetime | None = None,
) -> None:
    session.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user_id,
            AuthToken.purpose == purpose,
            AuthToken.used_at.is_(None),
        )
        .values(expires_at=now or utc_now())
    )


def list_users(
    session: Session,
    *,
    search: str | None,
    status: UserStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[User], int]:
    conditions: list[Any] = []
    if search:
        term = search.strip()
        if term:
            conditions.append(
                or_(
                    Person.email.contains(term, autoescape=True),
                    Person.first_name.contains(term, autoescape=True),
                    Person.last_name.contains(term, autoescape=True),
                    User.login_id.contains(term, autoescape=True),
                )
            )
    if status is not None:
        conditions.append(User.status == status.value)

    count_statement = (
        select(func.count()).select_from(User).join(Person, Person.id == User.person_id)
    )
    statement = select(User).join(Person, Person.id == User.person_id)
    if conditions:
        count_statement = count_statement.where(*conditions)
        statement = statement.where(*conditions)
    total = int(session.scalar(count_statement) or 0)
    users = list(
        session.scalars(
            statement.order_by(Person.last_name, Person.first_name, Person.email, User.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return users, total
