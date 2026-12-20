"""Security control tests for cookies, CORS, headers, and response exposure."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from backend.config import Settings
from backend.main import create_app
from backend.modules.identity.roles import Role
from backend.platform.db import Database
from tests.support import complete_mfa, create_account

PASSWORD = "Security-Horse-Battery-2026!Aa"


def create_user(database: Database, *, email: str, roles: tuple[Role, ...] = ()) -> str:
    return create_account(database, email=email, password=PASSWORD, roles=roles)


def login(client: TestClient, email: str) -> None:
    response = client.post(
        "/api/v1/auth/login", json={"login_id": email.split("@", 1)[0], "password": PASSWORD}
    )
    assert response.status_code == 200, response.text
    if response.json().get("next_step") == "MFA_SETUP":
        complete_mfa(client)


def test_cors_allow_list_allows_configured_origin_and_rejects_other_origins(
    client: TestClient,
) -> None:
    allowed = client.get(
        "/health/live",
        headers={"Origin": "http://localhost:5173"},
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"

    rejected = client.get(
        "/health/live",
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


def test_trusted_proxy_headers_rewrite_the_client_ip() -> None:
    captured: list[tuple[str, int]] = []

    async def app(scope: dict[str, object], receive: object, send: object) -> None:
        del receive, send
        client = scope["client"]
        assert isinstance(client, tuple)
        captured.append(client)

    async def receive() -> dict[str, object]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: object) -> None:
        del message

    middleware = ProxyHeadersMiddleware(app, trusted_hosts="*")
    asyncio.run(
        middleware(
            {
                "type": "http",
                "http_version": "1.1",
                "method": "GET",
                "scheme": "http",
                "path": "/",
                "raw_path": b"/",
                "query_string": b"",
                "headers": [(b"x-forwarded-for", b"203.0.113.10")],
                "client": ("172.18.0.5", 4321),
                "server": ("api", 8000),
            },
            receive,
            send,
        )
    )

    assert captured
    assert captured[0][0] == "203.0.113.10"


def test_reverse_proxy_security_configuration_is_present() -> None:
    root = Path(__file__).resolve().parents[1]
    config = (root / "deploy" / "nginx.conf").read_text(encoding="utf-8")
    compose = (root / "deploy" / "compose.yaml").read_text(encoding="utf-8")
    headers = (root / "deploy" / "security-headers.conf").read_text(encoding="utf-8")
    dockerfile = (root / "frontend" / "Dockerfile").read_text(encoding="utf-8")
    for required in (
        "listen 8443 ssl",
        "http2 on;",
        "include /etc/nginx/security-headers.conf;",
        "gzip_vary on;",
        "proxy_set_header X-Forwarded-Proto",
        "proxy_set_header X-Forwarded-For $remote_addr;",
        "location = /metrics",
        'Cache-Control "public, max-age=31536000, immutable"',
        'Cache-Control "no-cache"',
        "try_files $uri =404",
    ):
        assert required in config, required
    assert "proxy_add_x_forwarded_for" not in config
    assert 'FORWARDED_ALLOW_IPS: "*"' in compose
    for required in (
        "Strict-Transport-Security",
        "Content-Security-Policy",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Referrer-Policy",
        "Permissions-Policy",
    ):
        assert required in headers, required
    assert "COPY deploy/security-headers.conf /etc/nginx/security-headers.conf" in dockerfile


def _parse_nginx_size(raw: str) -> int:
    units = {"": 1, "k": 1024, "m": 1024**2, "g": 1024**3}
    suffix = raw[-1].lower() if raw[-1].isalpha() else ""
    number = raw[:-1] if suffix else raw
    return int(number) * units[suffix]


def test_reverse_proxy_body_limit_covers_submission_file_limits() -> None:
    root = Path(__file__).resolve().parents[1]
    config = (root / "deploy" / "nginx.conf").read_text(encoding="utf-8")
    env_example = (root / ".env.example").read_text(encoding="utf-8")
    compose = (root / "deploy" / "compose.yaml").read_text(encoding="utf-8")

    match = re.search(r"client_max_body_size\s+(\d+[kKmMgG]?)\s*;", config)
    assert match is not None
    nginx_limit = _parse_nginx_size(match.group(1))

    fields = Settings.model_fields
    manuscript_default = fields["submission_manuscript_max_bytes"].default
    auxiliary_default = fields["submission_auxiliary_max_bytes"].default
    assert manuscript_default == 200_000_000
    assert auxiliary_default == 1_000_000_000
    assert nginx_limit >= manuscript_default + auxiliary_default + 1_048_576

    assert f"TFEM_SUBMISSION_MANUSCRIPT_MAX_BYTES={manuscript_default}" in env_example
    assert f"TFEM_SUBMISSION_AUXILIARY_MAX_BYTES={auxiliary_default}" in env_example
    assert (
        "TFEM_SUBMISSION_MANUSCRIPT_MAX_BYTES: "
        f"${{TFEM_SUBMISSION_MANUSCRIPT_MAX_BYTES:-{manuscript_default}}}"
    ) in compose
    assert (
        "TFEM_SUBMISSION_AUXILIARY_MAX_BYTES: "
        f"${{TFEM_SUBMISSION_AUXILIARY_MAX_BYTES:-{auxiliary_default}}}"
    ) in compose
