"""HTTP authorization matrix for every Phase 0 role and foundation endpoint."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import ExitStack
from typing import cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import update

from backend.modules.identity.models import RoleAssignment, User, UserSession, UserStatus
from backend.modules.identity.passwords import hash_password
from backend.modules.identity.roles import Role
from backend.modules.people.models import Person
from backend.platform.db import Database

PASSWORD = "Matrix-Horse-Battery-2026!Aa"
ADMIN_ROLES = {Role.SUPERUSER, Role.CLERK_ADMIN}
FOUNDATION_ROLES = {Role.SUPERUSER, Role.CLERK_ADMIN, Role.CLERK_PLAIN}


def create_account(database: Database, role: Role) -> str:
    mfa_enabled = role is Role.SUPERUSER
    email = f"matrix-{role.value.lower()}@example.com"
    with database.write_session() as session:
        person = Person(
            first_name="Matrix",
            last_name=role.value.title(),
            email=email,
        )
        session.add(person)
        session.flush()
        user = User(
            person_id=person.id,
            login_id=f"matrix-{role.value.lower()}",
            status=UserStatus.ACTIVE.value,
            password_hash=hash_password(PASSWORD),
            mfa_enabled=mfa_enabled,
        )
        session.add(user)
        session.flush()
        session.add(RoleAssignment(user_id=user.id, role=role.value))
        return user.id


def login(client: TestClient, email: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": PASSWORD},
    )
    assert response.status_code == 200, response.text


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


@pytest.fixture
def role_clients(app: FastAPI, database: Database) -> Iterator[dict[Role, TestClient]]:
    clients: dict[Role, TestClient] = {}
    with ExitStack() as stack:
        for role in Role:
            user_id = create_account(database, role)
            client = stack.enter_context(TestClient(app))
            login(client, f"matrix-{role.value.lower()}@example.com")
            if role is Role.SUPERUSER:
                with database.write_session() as session:
                    session.execute(
                        update(UserSession)
                        .where(UserSession.user_id == user_id)
                        .values(mfa_verified=True)
                    )
                session_response = client.get("/api/v1/auth/session")
                assert session_response.status_code == 200
                assert session_response.json()["next_step"] is None
            clients[role] = client
        yield clients


def test_every_role_and_foundation_endpoint_authorization(
    role_clients: dict[Role, TestClient],
) -> None:
    list_endpoints = [
        "/api/v1/academic-years",
        "/api/v1/terms",
        "/api/v1/degrees",
        "/api/v1/knowledge-areas",
        "/api/v1/defence-calls",
        "/api/v1/teachers",
        "/api/v1/students",
        "/api/v1/external-persons",
        "/api/v1/admin/people",
    ]
    admin_endpoints = [
        "/api/v1/admin/users",
        "/api/v1/admin/roles",
        "/api/v1/admin/outbox/events",
    ]

    for role, client in role_clients.items():
        assert client.get("/api/v1/auth/session").status_code == 200
        expected_foundation = 200 if role in FOUNDATION_ROLES else 403
        for endpoint in list_endpoints:
            response = client.get(endpoint)
            assert response.status_code == expected_foundation, (role, endpoint, response.text)

        calls = client.get("/api/v1/terms/00000000-0000-0000-0000-000000000000/calls")
        assert calls.status_code == (404 if role in FOUNDATION_ROLES else 403), (
            role,
            calls.text,
        )

        expected_admin = 200 if role in ADMIN_ROLES else 403
        for endpoint in admin_endpoints:
            response = client.get(endpoint)
            assert response.status_code == expected_admin, (role, endpoint, response.text)

        year_code = f"MATRIX-{role.value}"
        year = client.post(
            "/api/v1/academic-years",
            headers=csrf(client),
            json={
                "code": year_code,
                "name": f"Matrix year {role.value}",
                "starts_on": "2027-09-01",
                "ends_on": "2028-08-31",
            },
        )
        assert year.status_code == (201 if role in ADMIN_ROLES else 403), (
            role,
            year.text,
        )

        teacher = client.post(
            "/api/v1/teachers",
            headers=csrf(client),
            json={
                "first_name": "Matrix",
                "last_name": role.value,
                "email": f"matrix-teacher-{role.value.lower()}@example.com",
            },
        )
        assert teacher.status_code == (201 if role in ADMIN_ROLES else 403), (
            role,
            teacher.text,
        )

        account = client.post(
            "/api/v1/admin/users",
            headers=csrf(client),
            json={
                "login_id": f"matrix-created-{role.value.lower()}",
                "first_name": "Created",
                "last_name": role.value,
                "email": f"matrix-created-{role.value.lower()}@example.com",
            },
        )
        assert account.status_code == (201 if role in ADMIN_ROLES else 403), (
            role,
            account.text,
        )

        mail = client.post(
            "/api/v1/admin/outbox/test-email",
            headers=csrf(client),
            json={
                "recipient": f"matrix-mail-{role.value.lower()}@example.com",
                "locale": "en",
                "dedupe_key": f"matrix-mail-{role.value.lower()}",
            },
        )
        assert mail.status_code == (202 if role in ADMIN_ROLES else 403), (
            role,
            mail.text,
        )

    # Missing CSRF must never be treated as an authorized mutation.
    for role in ADMIN_ROLES:
        client = role_clients[role]
        denied = client.post(
            "/api/v1/academic-years",
            json={
                "code": f"NO-CSRF-{role.value}",
                "name": "No CSRF",
                "starts_on": "2027-09-01",
                "ends_on": "2028-08-31",
            },
        )
        assert denied.status_code == 403
        assert cast(dict[str, object], denied.json())["code"] == "CSRF_INVALID"


def test_anonymous_requests_are_rejected_for_protected_endpoints(client: TestClient) -> None:
    for endpoint in (
        "/api/v1/academic-years",
        "/api/v1/teachers",
        "/api/v1/admin/users",
        "/api/v1/admin/outbox/events",
    ):
        response = client.get(endpoint)
        assert response.status_code == 401
        assert cast(dict[str, object], response.json())["code"] == "NOT_AUTHENTICATED"
