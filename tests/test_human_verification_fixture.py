"""Tests for the disposable human-verification environment fixture."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from backend.cli.human_verification import ACCOUNTS, PASSWORD, apply_fixture
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.models import User
from backend.modules.identity.roles import Role
from backend.modules.people.models import ExternalPerson, Person, Student, Teacher
from backend.modules.reference.models import Degree, DoubleDegreeBase
from backend.platform.db import Database


def _user_id(database: Database, login_id: str) -> str:
    with database.read_session() as session:
        user = identity_repository.get_user_by_login_id(session, login_id)
        assert user is not None
        return user.id


def test_human_verification_fixture_creates_accounts_and_degrees(
    database: Database,
    app: FastAPI,
) -> None:
    mfa_secrets = apply_fixture(database)

    assert set(mfa_secrets) == {"admin", "clerkadmin"}
    with database.read_session() as session:
        users: dict[str, User] = {}
        for spec in ACCOUNTS:
            user = identity_repository.get_user_by_login_id(session, spec.login_id)
            assert user is not None
            users[spec.login_id] = user
        assert identity_repository.roles_for_user(session, users["admin"].id) >= {
            Role.SUPERUSER,
            Role.CLERK_PLAIN,
        }
        assert identity_repository.roles_for_user(session, users["clerkadmin"].id) >= {
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
        }
        assert identity_repository.roles_for_user(session, users["vice"].id) >= {
            Role.VICEDEAN,
            Role.TEACHER,
        }
        assert identity_repository.roles_for_user(session, users["stud1"].id) == {Role.STUDENT}

        ginf = session.scalar(select(Degree).where(Degree.code == "GINF"))
        gtic = session.scalar(select(Degree).where(Degree.code == "GTIC"))
        ddst = session.scalar(select(Degree).where(Degree.code == "DDST"))
        assert ginf is not None and ginf.tfe_credits == 18
        assert gtic is not None and gtic.tfe_credits == 20
        assert ddst is not None and ddst.tfe_credits is None
        assert (
            session.scalar(
                select(func.count())
                .select_from(DoubleDegreeBase)
                .where(DoubleDegreeBase.double_degree_id == ddst.id)
            )
            == 2
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(Student)
                .where(Student.person_id == users["stud4"].person_id)
            )
            == 1
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(Teacher)
                .where(Teacher.person_id == users["teacher1"].person_id)
            )
            == 1
        )
        external = session.scalar(
            select(ExternalPerson)
            .join(Person, Person.id == ExternalPerson.person_id)
            .where(Person.email == "external1@example.com")
        )
        assert external is not None
        assert (
            session.scalar(select(Person).where(Person.email == "elena.bosch@example.com")) is None
        )
        assert session.scalar(select(Person).where(Person.email == "ana.puig@example.com")) is None
        assert session.scalar(select(Degree).where(Degree.code == "MINF")) is None

    with TestClient(app) as client:
        student_login = client.post(
            "/api/v1/auth/login",
            json={"login_id": "stud1", "password": PASSWORD},
        )
        assert student_login.status_code == 200, student_login.text
        assert student_login.json()["next_step"] is None

        admin_login = client.post(
            "/api/v1/auth/login",
            json={"login_id": "admin", "password": PASSWORD},
        )
        assert admin_login.status_code == 200, admin_login.text
        assert admin_login.json()["next_step"] == "MFA_VERIFY"


def test_human_verification_fixture_is_idempotent(database: Database) -> None:
    apply_fixture(database)
    first_ids = {spec.login_id: _user_id(database, spec.login_id) for spec in ACCOUNTS}

    apply_fixture(database)
    second_ids = {spec.login_id: _user_id(database, spec.login_id) for spec in ACCOUNTS}

    assert first_ids == second_ids
    with database.read_session() as session:
        assert session.scalar(
            select(func.count()).select_from(User).where(User.login_id.in_(first_ids.keys()))
        ) == len(ACCOUNTS)
