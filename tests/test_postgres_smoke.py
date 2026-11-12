"""PostgreSQL migration and API smoke test used by the CI database matrix."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr

from backend.config import Settings
from backend.main import create_app
from backend.modules.identity.roles import Role
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI
from tests.support import complete_mfa, create_account

POSTGRES_URL = os.environ.get("TFEM_TEST_POSTGRES_URL")
pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="TFEM_TEST_POSTGRES_URL is not configured",
)
PASSWORD = "Postgres-Smoke-2026!Aa"


def _migrate(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")


def test_postgres_migrations_and_authenticated_api_flow() -> None:
    assert POSTGRES_URL is not None
    suffix = uuid4().hex[:8]
    email = f"pg-{suffix}@example.com"
    database = Database(POSTGRES_URL)
    try:
        _migrate(POSTGRES_URL)
        create_account(
            database,
            email=email,
            password=PASSWORD,
            roles=(Role.CLERK_ADMIN,),
        )
        settings = Settings(
            environment="test",
            log_level="WARNING",
            database_url=POSTGRES_URL,
            secret_key=SecretStr("postgres-smoke-test-secret"),
            web_origins="http://localhost:5173",
        )
        with TestClient(create_app(settings)) as client:
            login = client.post(
                "/api/v1/auth/login",
                json={"login_id": email.split("@", 1)[0], "password": PASSWORD},
            )
            assert login.status_code == 200, login.text
            if login.json().get("next_step") == "MFA_SETUP":
                complete_mfa(client)
            headers = {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}

            degree = client.post(
                "/api/v1/degrees",
                headers=headers,
                json={
                    "code": f"PG-{suffix}",
                    "name": f"PostgreSQL degree {suffix}",
                    "level": "UNDERGRADUATE",
                    "tfe_credits": 12,
                },
            )
            assert degree.status_code == 201, degree.text
            assert client.get("/health/ready").status_code == 200
            assert client.get("/api/v1/admin/settings").status_code == 200
    finally:
        database.dispose()
