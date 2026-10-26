"""Shared pytest fixtures for API, database, and worker tests."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from backend.config import Settings
from backend.main import create_app
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI

os.environ.setdefault("TFEM_ENVIRONMENT", "test")
os.environ.setdefault("TFEM_SECRET_KEY", "test-only-secret")


def migrate_to_head(database_url: str) -> None:
    """Apply the packaged migrations to a database URL."""

    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def migrated_database_url(database_url: str) -> str:
    migrate_to_head(database_url)
    return database_url


@pytest.fixture
def database(migrated_database_url: str) -> Iterator[Database]:
    instance = Database(migrated_database_url)
    try:
        yield instance
    finally:
        instance.dispose()


@pytest.fixture
def app_settings(migrated_database_url: str) -> Settings:
    return Settings(
        environment="test",
        log_level="WARNING",
        database_url=migrated_database_url,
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
