"""Small persistence helpers for identity use cases."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from datetime import datetime
from typing import Any, cast

from sqlalchemy import func, or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from backend.modules.identity.models import (
    AuthToken,
    MfaPolicy,
    RoleAssignment,
    RoleAssignmentScope,
    User,
    UserSession,
    UserStatus,
)
from backend.modules.identity.roles import Role
from backend.modules.people.models import Person
from backend.shared.time import utc_now


def normalize_email(email: str) -> str:
    """Normalize an email address to the stored canonical form."""

    return email.strip().lower()


def normalize_login_id(login_id: str) -> str:
    """Normalize the external corporate login identifier."""

    return login_id.strip().lower()


def get_user(session: Session, user_id: str) -> User | None:
    return session.get(User, user_id)


def get_mfa_policy(session: Session) -> MfaPolicy | None:
    return session.get(MfaPolicy, "CLERKS")


def get_user_by_login_id(session: Session, login_id: str) -> User | None:
    return session.scalar(select(User).where(User.login_id == normalize_login_id(login_id)))


def get_user_by_email(session: Session, email: str) -> User | None:
    return session.scalar(
        select(User)
        .join(Person, Person.id == User.person_id)
        .where(Person.email == normalize_email(email))
    )


def roles_for_user(session: Session, user_id: str) -> set[Role]:
    values = session.scalars(
        select(RoleAssignment.role).where(RoleAssignment.user_id == user_id)
    ).all()
    return {Role(value) for value in values}


def roles_for_users(session: Session, user_ids: list[str]) -> dict[str, set[Role]]:
    grouped: dict[str, set[Role]] = defaultdict(set)
    if not user_ids:
        return grouped
    rows = session.execute(
        select(RoleAssignment.user_id, RoleAssignment.role).where(
            RoleAssignment.user_id.in_(user_ids)
        )
    ).all()
    for user_id, role in rows:
        grouped[user_id].add(Role(role))
    return grouped


def user_ids_with_roles(session: Session, roles: set[Role] | frozenset[Role]) -> list[str]:
    if not roles:
        return []
    return list(
        session.scalars(
            select(RoleAssignment.user_id)
            .where(RoleAssignment.role.in_([role.value for role in roles]))
            .distinct()
        ).all()
    )


def scopes_for_user(session: Session, user_id: str) -> dict[Role, frozenset[str]]:
    scopes: dict[Role, set[str]] = defaultdict(set)
    rows = session.execute(
        select(RoleAssignment.role, RoleAssignmentScope.degree_id)
        .join(RoleAssignmentScope, RoleAssignmentScope.assignment_id == RoleAssignment.id)
        .where(RoleAssignment.user_id == user_id)
    ).all()
    for role, degree_id in rows:
        scopes[Role(role)].add(degree_id)
    return {role: frozenset(values) for role, values in scopes.items()}


def scopes_for_users(
    session: Session, user_ids: list[str]
) -> dict[str, dict[Role, frozenset[str]]]:
    grouped: dict[str, dict[Role, set[str]]] = defaultdict(lambda: defaultdict(set))
    if not user_ids:
        return {}
    rows = session.execute(
        select(RoleAssignment.user_id, RoleAssignment.role, RoleAssignmentScope.degree_id)
        .join(RoleAssignmentScope, RoleAssignmentScope.assignment_id == RoleAssignment.id)
        .where(RoleAssignment.user_id.in_(user_ids))
    ).all()
    for user_id, role, degree_id in rows:
        grouped[user_id][Role(role)].add(degree_id)
    return {
        user_id: {role: frozenset(values) for role, values in role_map.items()}
        for user_id, role_map in grouped.items()
    }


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
        .join(RoleAssignment, RoleAssignment.user_id == User.id)
        .where(
            User.status == UserStatus.ACTIVE.value,
            RoleAssignment.role == Role.SUPERUSER.value,
        )
    )
    if exclude_user_id is not None:
        statement = statement.where(User.id != exclude_user_id)
    return int(session.scalar(statement) or 0)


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
