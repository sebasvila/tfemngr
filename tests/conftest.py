"""Shared pytest fixtures for API, database, and worker tests."""

from __future__ import annotations

import logging
import os
import shutil
from collections.abc import Iterator
from pathlib import Path

import pyotp
import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from backend.config import Settings
from backend.main import create_app
from backend.modules.identity.bootstrap import bootstrap_superuser
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI

SUPERUSER_EMAIL = "admin@example.com"
SUPERUSER_PASSWORD = "Initial-Horse-Battery-9"
SUPERUSER_NEW_PASSWORD = "Second-Horse-Battery-10"

os.environ.setdefault("TFEM_ENVIRONMENT", "test")
os.environ.setdefault("TFEM_SECRET_KEY", "test-only-secret")


def migrate_to_head(database_url: str) -> None:
    """Apply the packaged migrations to a database URL."""

    logging.getLogger("alembic").setLevel(logging.WARNING)
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    """An empty database URL for migration-specific tests."""

    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture(scope="session")
def migrated_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Migrate one SQLite database per pytest session."""

    path = tmp_path_factory.mktemp("fixture-db") / "template.db"
    migrate_to_head(f"sqlite:///{path}")
    return path


@pytest.fixture
def migrated_database_url(
    tmp_path: Path,
    migrated_template: Path,
) -> Iterator[str]:
    """Copy the session template into an isolated database per test."""

    path = tmp_path / "test.db"
    shutil.copyfile(migrated_template, path)
    for suffix in ("-wal", "-shm"):
        sidecar = migrated_template.with_name(migrated_template.name + suffix)
        if sidecar.exists():
            shutil.copyfile(sidecar, path.with_name(path.name + suffix))
    try:
        yield f"sqlite:///{path}"
    finally:
        path.unlink(missing_ok=True)
        for suffix in ("-wal", "-shm"):
            path.with_name(path.name + suffix).unlink(missing_ok=True)


@pytest.fixture
def database(migrated_database_url: str) -> Iterator[Database]:
    instance = Database(migrated_database_url)
    try:
        yield instance
    finally:
        instance.dispose()


@pytest.fixture
def app_settings(migrated_database_url: str, tmp_path: Path) -> Settings:
    return Settings(
        environment="test",
        log_level="WARNING",
        database_url=migrated_database_url,
        runtime_dir=str(tmp_path / "runtime"),
        secret_key=SecretStr("test-only-secret"),
        web_origins="http://localhost:5173",
    )


@pytest.fixture
def app(app_settings: Settings) -> FastAPI:
    return create_app(app_settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def _login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text


def _csrf_headers(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


@pytest.fixture
def superuser_client(
    app: FastAPI,
    database: Database,
    app_settings: Settings,
) -> Iterator[tuple[TestClient, dict[str, str], str]]:
    parts = ["Administrator"]
    bootstrap_superuser(
        database,
        app_settings,
        login_id="admin",
        email=SUPERUSER_EMAIL,
        first_name=parts[0],
        last_name=parts[1] if len(parts) > 1 else "Unknown",
        password=SUPERUSER_PASSWORD,
    )
    with TestClient(app) as client:
        _login(client, SUPERUSER_EMAIL, SUPERUSER_PASSWORD)
        headers = _csrf_headers(client)
        response = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": SUPERUSER_PASSWORD,
                "new_password": SUPERUSER_NEW_PASSWORD,
            },
            headers=headers,
        )
        assert response.status_code == 200, response.text
        response = client.post("/api/v1/auth/mfa/setup", headers=headers)
        assert response.status_code == 200, response.text
        secret = str(response.json()["secret"])
        response = client.post(
            "/api/v1/auth/mfa/enable",
            json={"code": pyotp.TOTP(secret).now()},
            headers=headers,
        )
        assert response.status_code == 200, response.text
        yield client, _csrf_headers(client), secret
