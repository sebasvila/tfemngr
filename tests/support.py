"""Test-only account factories for the profile-backed identity model."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import pyotp
from fastapi.testclient import TestClient
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from backend.modules.identity.models import (
    RoleAssignment,
    RoleAssignmentScope,
    User,
    UserStatus,
)
from backend.modules.identity.passwords import hash_password
from backend.modules.identity.roles import OPTIONAL_ROLES, ROLE_PROFILE_TYPE, Role
from backend.modules.people.models import (
    Person,
    Staff,
    Student,
    StudentTopicRequestAccess,
    Teacher,
)
from backend.modules.reference.models import Degree
from backend.platform.db import Database
from backend.shared.domain import DegreeLevel, RecordStatus, TopicRequestAccessStatus


def _degree(session: Session) -> Degree:
    degree = session.scalar(select(Degree).where(Degree.code == "TEST-DEG"))
    if degree is not None:
        return degree
    degree = Degree(
        code="TEST-DEG",
        name="Test degree",
        level=DegreeLevel.UNDERGRADUATE,
        tfe_credits=12,
        status=RecordStatus.ACTIVE.value,
    )
    session.add(degree)
    session.flush()
    return degree


def ensure_profiles_for_roles(session: Session, person: Person, roles: tuple[Role, ...]) -> None:
    """Create the profiles implied by a test role tuple."""

    wants_staff = any(
        role in {Role.SUPERUSER, Role.CLERK_ADMIN, Role.CLERK_PLAIN} for role in roles
    )
    wants_teacher = any(
        role in {Role.TEACHER, Role.VICEDEAN, Role.DEGREE_COORDINATOR} for role in roles
    )
    wants_student = Role.STUDENT in roles
    if not any((wants_staff, wants_teacher, wants_student)):
        wants_staff = True
    if wants_staff and person.staff is None:
        session.add(Staff(person_id=person.id, status=RecordStatus.ACTIVE.value))
    if wants_teacher and person.teacher is None:
        session.add(Teacher(person_id=person.id, status=RecordStatus.ACTIVE.value))
    if wants_student and person.student is None:
        student = Student(
            person_id=person.id,
            registrar_user_id=None,
            degree_id=_degree(session).id,
            status=RecordStatus.ACTIVE.value,
        )
        session.add(student)
        session.flush()
        session.add(
            StudentTopicRequestAccess(
                student_id=student.id,
                status=TopicRequestAccessStatus.ALLOWED.value,
                reason="Test student profile.",
            )
        )
    session.flush()


def create_account(
    database: Database,
    *,
    email: str,
    password: str,
    roles: tuple[Role, ...] = (),
    status: UserStatus = UserStatus.ACTIVE,
) -> str:
    """Create a profile-backed account suitable for identity tests."""

    with database.write_session() as session:
        person = session.scalar(select(Person).where(Person.email == email.lower()))
        if person is None:
            person = Person(
                first_name=email.split("@")[0],
                last_name="User",
                email=email.lower(),
            )
            session.add(person)
            session.flush()
        ensure_profiles_for_roles(session, person, roles)
        user = session.scalar(select(User).where(User.person_id == person.id))
        if user is None:
            user = User(
                person_id=person.id,
                login_id=email.split("@")[0],
                status=status.value,
                password_hash=hash_password(password) if status is UserStatus.ACTIVE else None,
            )
            session.add(user)
            session.flush()
        else:
            user.status = status.value
        for role in roles:
            if role not in OPTIONAL_ROLES:
                continue
            assignment = session.scalar(
                select(RoleAssignment).where(
                    RoleAssignment.user_id == user.id,
                    RoleAssignment.profile_type == ROLE_PROFILE_TYPE[role],
                    RoleAssignment.role == role.value,
                )
            )
            if assignment is None:
                session.add(
                    RoleAssignment(
                        user_id=user.id,
                        profile_type=ROLE_PROFILE_TYPE[role],
                        role=role.value,
                    )
                )
        return user.id


def set_role_scopes(
    database: Database,
    *,
    email: str,
    role: Role,
    degree_ids: tuple[str, ...],
) -> None:
    """Attach degree scopes to an existing optional role assignment."""

    with database.write_session() as session:
        user = session.scalar(select(User).join(User.person).where(Person.email == email))
        if user is None:
            raise AssertionError(f"Account {email} does not exist")
        assignment = session.scalar(
            select(RoleAssignment).where(
                RoleAssignment.user_id == user.id,
                RoleAssignment.role == role.value,
            )
        )
        if assignment is None:
            raise AssertionError(f"Role {role.value} is not assigned to {email}")
        for degree_id in degree_ids:
            session.add(
                RoleAssignmentScope(
                    assignment_id=assignment.id,
                    degree_id=degree_id,
                )
            )


def complete_mfa(client: TestClient) -> None:
    """Complete the pending first-login MFA setup for a test account."""

    headers: dict[str, str] = {"X-CSRF-Token": client.cookies.get("tfemngr_csrf", "") or ""}
    setup = client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert setup.status_code == 200, setup.text
    secret = str(setup.json()["secret"])
    enabled = client.post(
        "/api/v1/auth/mfa/enable",
        json={"code": pyotp.TOTP(secret).now()},
        headers=headers,
    )
    assert enabled.status_code == 200, enabled.text


@contextmanager
def count_selects(database: Database) -> Iterator[list[str]]:
    """Collect SELECT statements issued through the read engine."""

    statements: list[str] = []

    def before_cursor_execute(
        connection: object,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        del connection, cursor, parameters, context, executemany
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(database.read_engine, "before_cursor_execute", before_cursor_execute)
    try:
        yield statements
    finally:
        event.remove(database.read_engine, "before_cursor_execute", before_cursor_execute)
