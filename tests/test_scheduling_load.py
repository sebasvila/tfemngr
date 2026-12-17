"""Annual-ceiling scheduling load benchmark."""

from __future__ import annotations

import json
import os
import platform
import resource
import time
from dataclasses import asdict, dataclass, replace
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.modules.scheduling.execution import _load_snapshot
from backend.modules.scheduling.models import SchedulingRun
from backend.modules.scheduling.planner import (
    CpSatSchedulingPlanner,
    SchedulingSolverStatus,
)
from backend.modules.scheduling.worker import SchedulingWorker
from backend.platform.db import Database
from tests.load_scenario import seed_peak_call
from tests.test_committee_load import _authenticate, _fresh_postgres

pytestmark = pytest.mark.load

POSTGRES_URL = os.environ.get("TFEM_TEST_POSTGRES_URL")
PURE_TIME_LIMIT = 120
API_TIME_LIMIT = 180
LOAD_FAILURE_SECONDS = 300.0
PURE_REVIEW_SECONDS = 135.0
API_REVIEW_SECONDS = 195.0
MEMORY_REVIEW_MB = 2048.0
LOAD_NOW = datetime(2026, 11, 16, 8, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def fixed_load_now(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the deterministic peak-call slots ahead of the evaluation clock."""

    monkeypatch.setattr(
        "backend.modules.scheduling.execution.utc_now",
        lambda: LOAD_NOW,
    )


@dataclass(frozen=True)
class SchedulingMeasurement:
    scenario: str
    dialect: str
    targets: int
    pure_status: str
    pure_seconds: float
    pure_objective: int | None
    pure_stages: dict[str, int]
    api_status: str
    api_seconds: float
    api_objective: int | None
    assigned: int
    diagnostics: int
    peak_rss_mb: float
    threshold_exceeded: bool


def _peak_rss_mb() -> float:
    value = float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if platform.system() == "Darwin":
        value /= 1024 * 1024
    else:
        value /= 1024
    return round(value, 1)


def _report(measurement: SchedulingMeasurement) -> None:
    print("SCHEDULING_LOAD " + json.dumps(asdict(measurement), sort_keys=True))
    if measurement.threshold_exceeded:
        print(
            "WARNING: scheduling load exceeded a review threshold: "
            f"pure {measurement.pure_seconds:.1f} s, api {measurement.api_seconds:.1f} s, "
            f"{measurement.peak_rss_mb:.1f} MiB"
        )


def _configure_and_measure(
    client: TestClient,
    headers: dict[str, str],
    database: Database,
    *,
    call_id: str,
    scenario: str,
    dialect: str,
) -> SchedulingMeasurement:
    call = client.get(f"/api/v1/defence-calls/{call_id}")
    assert call.status_code == 200, call.text
    call_body = call.json()
    updated = client.patch(
        f"/api/v1/defence-calls/{call_id}",
        headers=headers,
        json={
            "version": call_body["version"],
            "solver_time_limit_seconds": API_TIME_LIMIT,
        },
    )
    assert updated.status_code == 200, updated.text
    call_body = updated.json()

    room_ids: list[str] = []
    for index, capacity in enumerate((1, 1, 1, 2)):
        response = client.post(
            "/api/v1/rooms",
            headers=headers,
            json={
                "code": f"LOAD-{scenario.upper()}-{index}",
                "name": f"Load room {index}",
                "concurrent_defences": capacity,
            },
        )
        assert response.status_code == 201, response.text
        room_ids.append(response.json()["id"])

    defence_start = date.fromisoformat(call_body["defence_starts_on"])
    defence_end = date.fromisoformat(call_body["defence_ends_on"])
    used_dates = {defence_start + timedelta(days=index) for index in range(11)}
    excluded_dates = [
        (defence_start + timedelta(days=index)).isoformat()
        for index in range((defence_end - defence_start).days + 1)
        if defence_start + timedelta(days=index) not in used_dates
    ]
    pattern = client.post(
        f"/api/v1/defence-calls/{call_id}/slot-patterns",
        headers=headers,
        json={
            "start_time": "09:00:00",
            "end_time": "18:00:00",
            "slot_size_minutes": 60,
            "excluded_dates": excluded_dates,
        },
    )
    assert pattern.status_code == 200, pattern.text

    committee_run = client.post(
        f"/api/v1/defence-calls/{call_id}/committee-runs",
        headers=headers,
        json={"scope": "CALL", "trigger": "MAIN"},
    )
    assert committee_run.status_code == 201, committee_run.text
    committee_body = committee_run.json()
    assert committee_body["status"] == "COMPLETED", committee_body
    assert committee_body["assigned_count"] == 224, committee_body

    run_response = client.post(
        f"/api/v1/defence-calls/{call_id}/scheduling-runs",
        headers=headers,
        json={"scope": "CALL", "trigger": "MAIN"},
    )
    assert run_response.status_code == 202, run_response.text
    run_body = run_response.json()
    assert run_body["target_count"] == 224, run_body

    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        snapshot = _load_snapshot(session, run)
    pure_request = replace(
        snapshot.planner_request(),
        parameters=replace(
            snapshot.parameters,
            solver_time_limit_seconds=PURE_TIME_LIMIT,
        ),
    )
    pure_started = time.perf_counter()
    pure_result = CpSatSchedulingPlanner().plan(pure_request)
    pure_seconds = time.perf_counter() - pure_started
    assert pure_result.status in {
        SchedulingSolverStatus.OPTIMAL,
        SchedulingSolverStatus.FEASIBLE,
    }, pure_result
    assert len(pure_result.assignments) == 224, pure_result
    assert not pure_result.diagnostics, pure_result

    api_started = time.perf_counter()
    worker = SchedulingWorker(database, worker_id=f"load-{scenario}-{uuid4().hex[:6]}")
    execution = worker.process_next()
    api_seconds = time.perf_counter() - api_started
    assert execution is not None, "the worker did not execute the scheduling run"
    assert execution.status == "COMPLETED", execution
    assert execution.assigned_count == 224, execution
    assert execution.diagnostic_count == 0, execution

    final = client.get(f"/api/v1/scheduling-runs/{run_body['id']}")
    assert final.status_code == 200, final.text
    final_body = final.json()
    assert final_body["status"] == "COMPLETED", final_body
    assert final_body["assigned_count"] == 224, final_body
    assert final_body["diagnostic_count"] == 0, final_body
    assert len(final_body["appointments"]) == 224, final_body

    with database.read_session() as session:
        completed_run = session.get(SchedulingRun, run_body["id"])
        assert completed_run is not None
        api_objective = completed_run.objective_value

    peak_rss_mb = _peak_rss_mb()
    measurement = SchedulingMeasurement(
        scenario=scenario,
        dialect=dialect,
        targets=224,
        pure_status=pure_result.status.value,
        pure_seconds=round(pure_seconds, 2),
        pure_objective=pure_result.objective_value,
        pure_stages=pure_result.stage_objectives,
        api_status=execution.status,
        api_seconds=round(api_seconds, 2),
        api_objective=api_objective,
        assigned=execution.assigned_count,
        diagnostics=execution.diagnostic_count,
        peak_rss_mb=peak_rss_mb,
        threshold_exceeded=(
            pure_seconds > PURE_REVIEW_SECONDS
            or api_seconds > API_REVIEW_SECONDS
            or peak_rss_mb > MEMORY_REVIEW_MB
        ),
    )
    _report(measurement)
    assert pure_seconds <= LOAD_FAILURE_SECONDS, measurement
    assert api_seconds <= LOAD_FAILURE_SECONDS, measurement
    return measurement


def test_peak_scheduling_on_sqlite(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del app
    client, headers, _ = superuser_client
    call = seed_peak_call(database, prefix=f"schload-{uuid4().hex[:6]}")
    measurement = _configure_and_measure(
        client,
        headers,
        database,
        call_id=call.call_id,
        scenario="api",
        dialect="sqlite",
    )
    assert measurement.assigned == 224


@pytest.mark.skipif(
    not POSTGRES_URL,
    reason="TFEM_TEST_POSTGRES_URL is not configured",
)
def test_peak_scheduling_on_postgres(tmp_path) -> None:
    database, settings = _fresh_postgres(tmp_path)
    try:
        call = seed_peak_call(database, prefix=f"pgschload-{uuid4().hex[:6]}")
        with TestClient(create_app(settings)) as client:
            headers = _authenticate(client, database, settings)
            measurement = _configure_and_measure(
                client,
                headers,
                database,
                call_id=call.call_id,
                scenario="postgres",
                dialect="postgres",
            )
        assert measurement.assigned == 224
    finally:
        database.dispose()
