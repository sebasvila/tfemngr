"""Worker lifecycle tests."""

from __future__ import annotations

import time
from pathlib import Path
from threading import Thread

import pytest

from backend.config import Settings
from backend.platform.db import Database
from backend.platform.mail import MemoryEmailPort
from backend.platform.schema import SchemaMismatchError
from backend.platform.worker_metrics import (
    WORKER_TASK_METRICS_FILENAME,
    read_worker_task_metrics,
)
from worker.main import Worker


def wait_for(path: Path, timeout: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            return True
        time.sleep(0.02)
    return False


def test_worker_starts_and_stops_cleanly(database: Database, tmp_path: Path) -> None:
    heartbeat = tmp_path / "worker-heartbeat"
    worker = Worker(database, heartbeat_path=heartbeat)
    thread = Thread(target=worker.run, daemon=True)

    thread.start()
    try:
        assert wait_for(heartbeat)
        worker.request_stop()
    finally:
        thread.join(timeout=3)

    assert not thread.is_alive()
    assert heartbeat.exists()


def test_worker_refuses_unmigrated_database(database_url: str, tmp_path: Path) -> None:
    database = Database(database_url)
    worker = Worker(database, heartbeat_path=tmp_path / "worker-heartbeat")
    try:
        with pytest.raises(SchemaMismatchError):
            worker.run()
    finally:
        database.dispose()


def test_worker_runs_maintenance_on_its_own_cadence(
    database: Database,
    app_settings: Settings,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = app_settings.model_copy(
        update={
            "runtime_dir": str(tmp_path),
            "worker_maintenance_interval_seconds": 60,
        }
    )
    current = [1000.0]
    calls: list[str] = []
    worker = Worker(
        database,
        heartbeat_path=tmp_path / "worker-heartbeat",
        email_port=MemoryEmailPort(),
        app_settings=settings,
        clock=lambda: current[0],
    )
    monkeypatch.setattr(
        "worker.main.disable_expired_accounts",
        lambda _: calls.append("accounts") or 0,
    )
    monkeypatch.setattr(
        "worker.main.expire_inactive_topics",
        lambda _: calls.append("topics") or 0,
    )

    worker.process_once()
    assert calls == ["accounts", "topics"]

    worker.process_once()
    assert calls == ["accounts", "topics"]

    current[0] += 60
    worker.process_once()
    assert calls == ["accounts", "topics", "accounts", "topics"]

    metrics = read_worker_task_metrics(tmp_path / WORKER_TASK_METRICS_FILENAME)
    assert set(metrics) == {"expire_accounts", "expire_topics"}
    assert all(metric.failures == 0 for metric in metrics.values())
    assert all(metric.duration_seconds >= 0 for metric in metrics.values())
