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
from backend.modules.identity.roles import Role
from backend.platform.db import Database
from backend.platform.logging import JsonFormatter
from backend.platform.worker_metrics import (
    WORKER_TASK_METRICS_FILENAME,
    WorkerTaskMetrics,
)
from tests.support import create_account

PASSWORD = "Observability-Horse-2026!Aa"


def create_user(database: Database, email: str) -> str:
    return create_account(database, email=email, password=PASSWORD, roles=(Role.TEACHER,))


def login(client: TestClient, email: str) -> None:
    response = client.post(
        "/api/v1/auth/login", json={"login_id": email.split("@", 1)[0], "password": PASSWORD}
    )
    assert response.status_code == 200, response.text


def test_metrics_expose_database_outbox_disk_and_heartbeats(client: TestClient) -> None:
    assert client.get("/health/live").status_code == 200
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
    assert (
        'tfemngr_http_request_duration_seconds_bucket{method="GET",status="200",le="0.005"}' in body
    )
    assert 'tfemngr_http_request_duration_seconds_count{method="GET",status="200"}' in body


def test_metrics_expose_worker_task_durations(
    app: FastAPI,
    client: TestClient,
    tmp_path: Path,
) -> None:
    app.state.settings = app.state.settings.model_copy(update={"runtime_dir": str(tmp_path)})
    metrics = WorkerTaskMetrics(tmp_path / WORKER_TASK_METRICS_FILENAME)
    metrics.record("expire_accounts", 0.25, failed=False)
    metrics.record("expire_accounts", 0.5, failed=True)

    response = client.get("/metrics")

    assert response.status_code == 200
    body = response.text
    assert 'tfemngr_worker_task_duration_seconds{task="expire_accounts"} 0.500000' in body
    assert 'tfemngr_worker_task_completed_timestamp_seconds{task="expire_accounts"}' in body
    assert 'tfemngr_worker_task_failures_total{task="expire_accounts"} 1' in body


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
    assert record["client_ip"] == "testclient"
    assert record["status"] == 200
    assert record["duration_ms"] >= 0


def test_runtime_dir_is_read_from_the_documented_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TFEM_RUNTIME_DIR", "/run/tfemngr")
    assert Settings().runtime_dir == "/run/tfemngr"
