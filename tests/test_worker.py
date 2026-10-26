"""Worker lifecycle tests."""

from __future__ import annotations

import time
from pathlib import Path
from threading import Thread

import pytest

from backend.platform.db import Database
from backend.platform.schema import SchemaMismatchError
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
