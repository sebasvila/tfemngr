"""Security control tests for cookies, CORS, headers, and response exposure."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from backend.config import Settings
from backend.main import create_app
from backend.modules.identity.models import RoleAssignment, User, UserStatus
from backend.modules.identity.passwords import hash_password
from backend.modules.identity.roles import Role
from backend.modules.people.models import Person
from backend.platform.db import Database

PASSWORD = "Security-Horse-Battery-2026!Aa"


def create_user(database: Database, *, email: str, roles: tuple[Role, ...] = ()) -> str:
    with database.write_session() as session:
        person = Person(
            first_name="Security",
            last_name="User",
            email=email,
        )
        session.add(person)
        session.flush()
        user = User(
            person_id=person.id,
            login_id=email.split("@")[0],
            status=UserStatus.ACTIVE.value,
            password_hash=hash_password(PASSWORD),
        )
        session.add(user)
        session.flush()
        for role in roles:
            session.add(RoleAssignment(user_id=user.id, role=role.value))
        return user.id


def login(client: TestClient, email: str) -> None:
    response = client.post(
        "/api/v1/auth/login", json={"login_id": email.split("@", 1)[0], "password": PASSWORD}
    )
    assert response.status_code == 200, response.text


def test_cors_allow_list_allows_configured_origin_and_rejects_other_origins(
    client: TestClient,
) -> None:
    allowed = client.get(
        "/api/v1/system/info",
        headers={"Origin": "http://localhost:5173"},
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"

    rejected = client.get(
        "/api/v1/system/info",
        headers={"Origin": "https://attacker.example"},
    )
    assert rejected.status_code == 200
    assert "Access-Control-Allow-Origin" not in rejected.headers


def test_cross_origin_unsafe_request_is_rejected(
    client: TestClient,
    database: Database,
) -> None:
    create_user(database, email="origin@example.com")
    body = {"login_id": "origin", "password": PASSWORD}
    rejected = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "https://attacker.example"},
        json=body,
    )
    assert rejected.status_code == 403
    assert rejected.json()["code"] == "CSRF_INVALID"

    allowed = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://localhost:5173"},
        json=body,
    )
    assert allowed.status_code == 200, allowed.text

    referer_rejected = client.post(
        "/api/v1/auth/logout",
        headers={"Referer": "https://attacker.example/page"},
    )
    assert referer_rejected.status_code == 403
    assert referer_rejected.json()["code"] == "CSRF_INVALID"


def test_production_cookies_are_secure_http_only_and_csrf_is_readable(
    migrated_database_url: str,
    database: Database,
) -> None:
    create_user(database, email="production@example.com")
    production = Settings(
        environment="production",
        log_level="WARNING",
        database_url=migrated_database_url,
        secret_key=SecretStr("production-secret-value-with-at-least-32-chars"),
        web_origins="https://thesis.example.edu",
        email_transport="google",
        smtp_username="mailer@example.edu",
        smtp_password=SecretStr("not-a-real-password"),
        smtp_security="starttls",
    )
    assert production.secure_cookies is True
    app = create_app(production)
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/auth/login",
            json={"login_id": "production", "password": PASSWORD},
        )
        assert response.status_code == 200, response.text
        cookies = response.headers.get_list("set-cookie")
        session_cookie = next(cookie for cookie in cookies if "tfemngr_session=" in cookie)
        csrf_cookie = next(cookie for cookie in cookies if "tfemngr_csrf=" in cookie)
        assert "Secure" in session_cookie
        assert "HttpOnly" in session_cookie
        assert "SameSite=lax" in session_cookie
        assert "Secure" in csrf_cookie
        assert "HttpOnly" not in csrf_cookie


def test_session_and_admin_projections_do_not_expose_secret_material(
    app: FastAPI,
    database: Database,
) -> None:
    user_id = create_user(database, email="projection@example.com", roles=(Role.CLERK_ADMIN,))
    with TestClient(app) as client:
        login(client, "projection@example.com")
        session = client.get("/api/v1/auth/session")
        admin_users = client.get("/api/v1/admin/users")

    for body in (session.json(), admin_users.json()):
        serialized = json.dumps(body)
        assert "password_hash" not in serialized
        assert "mfa_secret_encrypted" not in serialized
        assert "token_hash" not in serialized
        assert PASSWORD not in serialized
        assert user_id in serialized


def test_reverse_proxy_security_configuration_is_present() -> None:
    root = Path(__file__).resolve().parents[1]
    config = (root / "deploy" / "nginx.conf").read_text(encoding="utf-8")
    for required in (
        "listen 8443 ssl",
        "Strict-Transport-Security",
        "Content-Security-Policy",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Referrer-Policy",
        "Permissions-Policy",
        "proxy_set_header X-Forwarded-Proto",
        "location = /metrics",
    ):
        assert required in config, required
