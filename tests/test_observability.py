"""Observability tests for metrics, readiness, and correlated JSON logs."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.config import Settings
from backend.modules.identity.models import RoleAssignment, User, UserStatus
from backend.modules.identity.passwords import hash_password
from backend.modules.identity.roles import Role
from backend.modules.people.models import Person
from backend.platform.db import Database
from backend.platform.logging import JsonFormatter

PASSWORD = "Observability-Horse-2026!Aa"


def create_user(database: Database, email: str) -> str:
    with database.write_session() as session:
        person = Person(
            first_name="Observability",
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
        session.add(RoleAssignment(user_id=user.id, role=Role.TEACHER.value))
        return user.id


def login(client: TestClient, email: str) -> None:
    response = client.post(
        "/api/v1/auth/login", json={"login_id": email.split("@", 1)[0], "password": PASSWORD}
    )
    assert response.status_code == 200, response.text


def test_metrics_expose_database_outbox_disk_and_heartbeats(client: TestClient) -> None:
    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    body = response.text
    assert "tfemngr_info{" in body
    assert "tfemngr_database_up 1" in body
    assert "tfemngr_schema_current 1" in body
    assert 'tfemngr_outbox_events{status="PENDING"} 0' in body
    assert "tfemngr_outbox_oldest_pending_age_seconds" in body
    assert "tfemngr_disk_free_bytes{" in body
    assert "tfemngr_disk_total_bytes{" in body
    assert "tfemngr_worker_heartbeat_age_seconds" in body
    assert "tfemngr_backup_heartbeat_age_seconds" in body
    assert "tfemngr_http_requests_total" in body


def test_readiness_fails_when_schema_is_stale(client: TestClient, database: Database) -> None:
    with database.write_session() as session:
        session.execute(text("UPDATE alembic_version SET version_num = '0005_user_locale'"))

    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["code"] == "NOT_READY"


def test_readiness_fails_when_database_is_unavailable(
    app: FastAPI,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable() -> None:
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(app.state.database, "ping", unavailable)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["code"] == "NOT_READY"


@pytest.fixture
def access_log_records() -> Iterator[list[dict[str, object]]]:
    records: list[dict[str, object]] = []

    class CaptureHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            records.append(json.loads(self.format(record)))

    handler = CaptureHandler()
    handler.setFormatter(JsonFormatter())
    access_logger = logging.getLogger("tfemngr.access")
    previous_level = access_logger.level
    access_logger.setLevel(logging.INFO)
    access_logger.addHandler(handler)
    try:
        yield records
    finally:
        access_logger.removeHandler(handler)
        access_logger.setLevel(previous_level)


def test_access_logs_correlate_request_and_actor(
    app: FastAPI,
    database: Database,
    access_log_records: list[dict[str, object]],
    tmp_path: Path,
) -> None:
    del tmp_path
    user_id = create_user(database, "logs@example.com")
    with TestClient(app) as client:
        login(client, "logs@example.com")
        response = client.get(
            "/api/v1/auth/session",
            headers={"X-Request-ID": "correlation-test-1"},
        )
        assert response.status_code == 200

    correlated = [
        record for record in access_log_records if record.get("route") == "/api/v1/auth/session"
    ]
    assert correlated
    record = correlated[-1]
    assert record["request_id"] == "correlation-test-1"
    assert record["actor_user_id"] == user_id
    assert record["status"] == 200
    assert record["duration_ms"] >= 0


def test_runtime_dir_is_read_from_the_documented_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TFEM_RUNTIME_DIR", "/run/tfemngr")
    assert Settings().runtime_dir == "/run/tfemngr"
