"""HTTP authorization matrix for every Phase 0 role and foundation endpoint."""

from __future__ import annotations

import inspect
import re
from collections.abc import Iterator
from contextlib import ExitStack
from typing import cast

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import update

from backend.modules.identity.models import User, UserSession
from backend.modules.identity.roles import ROLE_PERMISSIONS, Permission, Role
from backend.modules.registrar.templates import IMPORT_PERMISSIONS
from backend.platform.db import Database
from tests.support import complete_mfa
from tests.support import create_account as create_profile_account

PASSWORD = "Matrix-Horse-Battery-2026!Aa"
ADMIN_ROLES = {Role.SUPERUSER, Role.CLERK_ADMIN}
FOUNDATION_ROLES = {Role.SUPERUSER, Role.CLERK_ADMIN, Role.CLERK_PLAIN}


def create_account(database: Database, role: Role) -> str:
    email = f"matrix-{role.value.lower()}@example.com"
    user_id = create_profile_account(
        database,
        email=email,
        password=PASSWORD,
        roles=(role,),
    )
    if role is Role.SUPERUSER:
        with database.write_session() as session:
            user = session.get(User, user_id)
            assert user is not None
            user.mfa_enabled = True
    return user_id


def login(client: TestClient, email: str) -> dict[str, object]:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    state = response.json()
    if state.get("next_step") == "MFA_SETUP":
        complete_mfa(client)
    return state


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


EFFECTIVE_ROLES: dict[Role, frozenset[Role]] = {
    Role.SUPERUSER: frozenset({Role.SUPERUSER}),
    Role.CLERK_ADMIN: frozenset({Role.CLERK_ADMIN, Role.CLERK_PLAIN}),
    Role.CLERK_PLAIN: frozenset({Role.CLERK_PLAIN}),
    Role.VICEDEAN: frozenset({Role.VICEDEAN, Role.TEACHER}),
    Role.TEACHER: frozenset({Role.TEACHER}),
    Role.DEGREE_COORDINATOR: frozenset({Role.DEGREE_COORDINATOR, Role.TEACHER}),
    Role.STUDENT: frozenset({Role.STUDENT}),
}


def _effective_permissions(role: Role) -> frozenset[Permission]:
    permissions: set[Permission] = set()
    for effective in EFFECTIVE_ROLES[role]:
        permissions.update(ROLE_PERMISSIONS[effective])
    return frozenset(permissions)


def _permission_from_callable(
    call: object,
    seen: set[int],
) -> Permission | None:
    if call is None or id(call) in seen:
        return None
    seen.add(id(call))
    for cell in getattr(call, "__closure__", None) or ():
        try:
            value = cell.cell_contents
        except ValueError:
            continue
        if isinstance(value, Permission):
            return value
    try:
        signature = inspect.signature(call)
    except (TypeError, ValueError):
        return None
    for parameter in signature.parameters.values():
        dependency = getattr(parameter.default, "dependency", None)
        if dependency is not None:
            found = _permission_from_callable(dependency, seen)
            if found is not None:
                return found
    return None


def _route_permission(route: APIRoute) -> Permission | None:
    dependant = getattr(route, "dependant", None)
    if dependant is None:
        return None
    stack = list(dependant.dependencies)
    seen: set[int] = set()
    while stack:
        dependency = stack.pop()
        if id(dependency) in seen:
            continue
        seen.add(id(dependency))
        found = _permission_from_callable(dependency.call, set())
        if found is not None:
            return found
        stack.extend(dependency.dependencies)
    return None


def _iter_api_routes(router: object, prefix: str = "") -> Iterator[tuple[str, APIRoute]]:
    for route in getattr(router, "routes", []):
        if type(route).__name__ == "_IncludedRouter":
            yield from _iter_api_routes(
                route.original_router,
                prefix + (route.include_context.prefix or ""),
            )
        elif isinstance(route, APIRoute):
            path = prefix + route.path
            if path.startswith("/api/v1"):
                yield path, route


def _dummy_path(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000000", path)


def _allowed_roles(path: str, permission: Permission | None) -> set[Role]:
    if path.startswith("/api/v1/registrar/import"):
        return {role for role in Role if _effective_permissions(role) & IMPORT_PERMISSIONS}
    if path == "/api/v1/system/info":
        return {Role.SUPERUSER}
    assert permission is not None, f"{path} has no permission dependency"
    return {role for role in Role if permission in _effective_permissions(role)}


def test_every_api_route_enforces_its_permission_for_every_role(
    app: FastAPI,
    role_clients: dict[Role, TestClient],
) -> None:
    checked = 0
    for path, route in _iter_api_routes(app.router):
        if path.startswith("/api/v1/auth"):
            continue
        permission = _route_permission(route)
        allowed = _allowed_roles(path, permission)
        methods = sorted((route.methods or set()) - {"HEAD", "OPTIONS"})
        assert len(methods) == 1, (path, methods)
        method = methods[0]
        url = _dummy_path(path)
        for role, client in role_clients.items():
            if role in allowed:
                continue
            headers = csrf(client) if method in {"POST", "PUT", "PATCH", "DELETE"} else {}
            response = client.request(method, url, headers=headers)
            assert response.status_code == 403, (
                role,
                method,
                path,
                permission,
                response.text,
            )
            checked += 1
    assert checked >= 200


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


def test_phase_one_role_and_object_surface_authorization(
    role_clients: dict[Role, TestClient],
) -> None:
    read_surfaces = {
        "/api/v1/topics": {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
            Role.VICEDEAN,
            Role.TEACHER,
            Role.DEGREE_COORDINATOR,
            Role.STUDENT,
        },
        "/api/v1/topic-requests": {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
            Role.VICEDEAN,
            Role.TEACHER,
            Role.DEGREE_COORDINATOR,
            Role.STUDENT,
        },
        "/api/v1/confidentiality-requests": {Role.SUPERUSER, Role.VICEDEAN},
        "/api/v1/registrar/tasks": {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
        },
        "/api/v1/registrar/import-templates": {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
        },
        "/api/v1/registrar/imports": {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
        },
        "/api/v1/admin/settings/topic-inactivity": {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
        },
        "/api/v1/admin/settings/email-signature": {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
        },
    }
    for surface, allowed in read_surfaces.items():
        for role, client in role_clients.items():
            response = client.get(surface)
            expected = 200 if role in allowed else 403
            assert response.status_code == expected, (role, surface, response.text)

    form_option_roles = {
        Role.TEACHER,
        Role.VICEDEAN,
        Role.DEGREE_COORDINATOR,
    }
    for role, client in role_clients.items():
        response = client.get("/api/v1/topics/form-options")
        expected = 200 if role in form_option_roles else 403
        assert response.status_code == expected, (role, response.text)

    for role, client in role_clients.items():
        response = client.get("/api/v1/theses/00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404, (role, response.text)

    eligibility_roles = {
        Role.SUPERUSER,
        Role.CLERK_ADMIN,
        Role.CLERK_PLAIN,
        Role.VICEDEAN,
    }
    enrolment_roles = {
        Role.SUPERUSER,
        Role.CLERK_ADMIN,
        Role.CLERK_PLAIN,
        Role.VICEDEAN,
        Role.TEACHER,
        Role.DEGREE_COORDINATOR,
        Role.STUDENT,
    }
    for role, client in role_clients.items():
        response = client.get("/api/v1/terms/00000000-0000-0000-0000-000000000000/eligibility")
        expected = 404 if role in eligibility_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.get("/api/v1/theses/00000000-0000-0000-0000-000000000000/attempts")
        expected = 404 if role in enrolment_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.get("/api/v1/attempts/00000000-0000-0000-0000-000000000000")
        expected = 404 if role in enrolment_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.get("/api/v1/me/term-calendar")
        expected = 200 if role is Role.STUDENT else 403
        assert response.status_code == expected, (role, response.text)

        # Every Phase 2 role holds COMMITTEE_READ; object access is exercised
        # in the committee tests.
        for endpoint in (
            "/api/v1/committee-runs/00000000-0000-0000-0000-000000000000",
            "/api/v1/committees/00000000-0000-0000-0000-000000000000",
            "/api/v1/committee-replacements/00000000-0000-0000-0000-000000000000",
        ):
            response = client.get(endpoint)
            assert response.status_code == 404, (role, endpoint, response.text)

        response = client.post(
            "/api/v1/defence-calls/00000000-0000-0000-0000-000000000000/committee-runs",
            headers=csrf(client),
            json={"scope": "CALL", "trigger": "MAIN"},
        )
        committee_run_roles = {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
        }
        expected = 404 if role in committee_run_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.post(
            "/api/v1/committees/00000000-0000-0000-0000-000000000000/issues",
            headers=csrf(client),
            json={"reason": "Matrix authorization check."},
        )
        # VICEDEAN and DEGREE_COORDINATOR carry a Teacher profile baseline.
        issue_roles = {
            Role.SUPERUSER,
            Role.TEACHER,
            Role.VICEDEAN,
            Role.DEGREE_COORDINATOR,
        }
        expected = 404 if role in issue_roles else 403
        assert response.status_code == expected, (role, response.text)

        replace_roles = {Role.SUPERUSER, Role.VICEDEAN}
        response = client.post(
            "/api/v1/committees/00000000-0000-0000-0000-000000000000/replacements",
            headers=csrf(client),
            json={
                "scope": "SINGLE_MEMBER",
                "replaced_committee_member_id": "00000000-0000-0000-0000-000000000000",
                "reason": "Matrix authorization check.",
            },
        )
        expected = 404 if role in replace_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.post(
            "/api/v1/committee-replacements/00000000-0000-0000-0000-000000000000/approve",
            headers=csrf(client),
            json={"version": 1, "reason": "Matrix authorization check."},
        )
        expected = 404 if role in replace_roles else 403
        assert response.status_code == expected, (role, response.text)

        scheduling_read_roles = {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
            Role.VICEDEAN,
            Role.TEACHER,
            Role.DEGREE_COORDINATOR,
            Role.STUDENT,
        }
        for endpoint in (
            "/api/v1/scheduling-runs/00000000-0000-0000-0000-000000000000",
            "/api/v1/defence-calls/00000000-0000-0000-0000-000000000000/appointments",
        ):
            response = client.get(endpoint)
            expected = 404 if role in scheduling_read_roles else 403
            assert response.status_code == expected, (role, endpoint, response.text)

        for endpoint in (
            "/api/v1/me/committees",
            "/api/v1/me/defence-appointments",
        ):
            response = client.get(endpoint)
            assert response.status_code == 200, (role, endpoint, response.text)

        reviewer_roles = {Role.SUPERUSER, Role.VICEDEAN}
        for endpoint in (
            "/api/v1/committee-issues",
            "/api/v1/committee-replacements",
        ):
            response = client.get(endpoint)
            expected = 200 if role in reviewer_roles else 403
            assert response.status_code == expected, (role, endpoint, response.text)

        run_list_roles = {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
            Role.VICEDEAN,
        }
        response = client.get(
            "/api/v1/defence-calls/00000000-0000-0000-0000-000000000000/scheduling-runs"
        )
        expected = 404 if role in run_list_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.post(
            "/api/v1/defence-calls/00000000-0000-0000-0000-000000000000/scheduling-runs",
            headers=csrf(client),
            json={"scope": "CALL", "trigger": "MAIN"},
        )
        scheduling_run_roles = {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
        }
        expected = 404 if role in scheduling_run_roles else 403
        assert response.status_code == expected, (role, response.text)

        confirm_roles = {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
        }
        response = client.post(
            "/api/v1/scheduling-runs/00000000-0000-0000-0000-000000000000/confirm",
            headers=csrf(client),
            json={"version": 1},
        )
        bulk_confirm_roles = {Role.SUPERUSER, Role.CLERK_ADMIN}
        expected = 404 if role in bulk_confirm_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.post(
            "/api/v1/defence-appointments/00000000-0000-0000-0000-000000000000/confirm",
            headers=csrf(client),
            json={"version": 1},
        )
        expected = 404 if role in confirm_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.post(
            "/api/v1/defence-appointments/00000000-0000-0000-0000-000000000000/move",
            headers=csrf(client),
            json={
                "version": 1,
                "slot_id": "00000000-0000-0000-0000-000000000000",
            },
        )
        expected = 404 if role in confirm_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.post(
            "/api/v1/defence-appointments/00000000-0000-0000-0000-000000000000/cancel",
            headers=csrf(client),
            json={
                "version": 1,
                "reason": "Matrix authorization check.",
            },
        )
        expected = 404 if role in confirm_roles else 403
        assert response.status_code == expected, (role, response.text)

        reschedule_roles = {Role.SUPERUSER, Role.CLERK_ADMIN}
        response = client.post(
            "/api/v1/defence-appointments/00000000-0000-0000-0000-000000000000/reschedule",
            headers=csrf(client),
            json={
                "version": 1,
                "slot_id": "00000000-0000-0000-0000-000000000000",
                "reason": "Matrix authorization check.",
            },
        )
        expected = 404 if role in reschedule_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.post(
            "/api/v1/terms/00000000-0000-0000-0000-000000000000/eligibility-runs",
            headers=csrf(client),
        )
        eligibility_run_roles = {
            Role.SUPERUSER,
            Role.CLERK_ADMIN,
            Role.CLERK_PLAIN,
        }
        expected = 404 if role in eligibility_run_roles else 403
        assert response.status_code == expected, (role, response.text)

        response = client.post(
            "/api/v1/attempts/00000000-0000-0000-0000-000000000000/cancel",
            headers=csrf(client),
            json={"reason": "Matrix authorization check.", "version": 1},
        )
        cancel_roles = {Role.SUPERUSER, Role.CLERK_ADMIN}
        expected = 404 if role in cancel_roles else 403
        assert response.status_code == expected, (role, response.text)
