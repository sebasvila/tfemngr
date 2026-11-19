"""Peak-call load benchmark for the committee engine.

Records elapsed time and peak memory for a synthetic 224-attempt call, first on
the pure planner and then through the authenticated API on SQLite and, when
``TFEM_TEST_POSTGRES_URL`` is configured, PostgreSQL.

The contract treats a run above 60 seconds or 1 GiB as a stop-and-review trigger
for the OR-Tools escalation path, not as a test failure. The benchmark therefore
always records and annotates the numbers and only fails on correctness.
"""

from __future__ import annotations

import json
import os
import platform
import resource
import signal
import sys
import time
from dataclasses import asdict, dataclass
from uuid import uuid4

import pyotp
import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine

from backend.config import Settings
from backend.main import create_app
from backend.modules.committees.planner import (
    DeterministicBacktrackingPlanner,
    generate_candidates,
)
from backend.modules.identity.bootstrap import bootstrap_superuser
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI
from tests.load_scenario import PEAK_TARGETS, PEAK_TEACHERS, peak_plan_request, seed_peak_call

pytestmark = pytest.mark.load

POSTGRES_URL = os.environ.get("TFEM_TEST_POSTGRES_URL")
PASSWORD = "Peak-Load-2026!Aa"
NEXT_PASSWORD = "Peak-Load-2027!Bb"
MAX_SECONDS = 60.0
MAX_MEMORY_MB = 1024.0
LANE_GUARD_SECONDS = 300

SUPERUSER_EMAIL = "peak.admin@example.com"


@dataclass(frozen=True)
class Measurement:
    scenario: str
    dialect: str
    targets: int
    teachers: int
    assigned: int
    diagnostics: int
    candidates: int
    nodes: int
    budget_exhausted: bool
    candidate_seconds: float
    plan_seconds: float
    total_seconds: float
    peak_rss_mb: float
    threshold_exceeded: bool


def _peak_rss_mb() -> float:
    value = float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if platform.system() == "Darwin":
        value /= 1024 * 1024
    else:
        value /= 1024
    return round(value, 1)


class _LaneGuardExpired(Exception):
    pass


def _arm_lane_guard(seconds: int = LANE_GUARD_SECONDS):
    if not hasattr(signal, "SIGALRM"):
        return False

    def handler(signum: int, frame: object) -> None:
        raise _LaneGuardExpired

    signal.signal(signal.SIGALRM, handler)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    return True


def _disarm_lane_guard(armed: bool) -> None:
    if armed:
        signal.setitimer(signal.ITIMER_REAL, 0)


def _report(measurement: Measurement) -> None:
    record = asdict(measurement)
    print("COMMITTEE_LOAD " + json.dumps(record, sort_keys=True))
    if measurement.threshold_exceeded:
        message = (
            "Committee peak-call load exceeded the 60 s or 1 GiB review trigger: "
            f"{measurement.total_seconds:.1f} s, {measurement.peak_rss_mb:.1f} MiB. "
            "Record it for the OR-Tools escalation review."
        )
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::warning title=Committee load trigger::{message}")
        else:
            print(f"WARNING: {message}")


def _measure(scenario: str, dialect: str, action, *, targets: int, teachers: int) -> Measurement:
    armed = _arm_lane_guard()
    started = time.perf_counter()
    try:
        result = action()
    except _LaneGuardExpired:  # pragma: no cover - only on a pathological run
        pytest.fail(f"committee load benchmark exceeded the {LANE_GUARD_SECONDS} s lane guard")
    finally:
        total = time.perf_counter() - started
        _disarm_lane_guard(armed)
    # Live-set RSS is the meaningful peak here; tracemalloc would distort the
    # timing it is meant to observe.
    peak_rss_mb = _peak_rss_mb()
    measurement = Measurement(
        scenario=scenario,
        dialect=dialect,
        targets=targets,
        teachers=teachers,
        assigned=len(result.assignments),
        diagnostics=len(result.diagnostics),
        candidates=result.candidate_count,
        nodes=result.nodes_visited,
        budget_exhausted=result.budget_exhausted,
        candidate_seconds=0.0,
        plan_seconds=round(total, 2),
        total_seconds=round(total, 2),
        peak_rss_mb=peak_rss_mb,
        threshold_exceeded=total > MAX_SECONDS or peak_rss_mb > MAX_MEMORY_MB,
    )
    _report(measurement)
    return measurement


def test_peak_planner_is_bounded_and_deterministic() -> None:
    request = peak_plan_request()
    planner = DeterministicBacktrackingPlanner()

    candidate_started = time.perf_counter()
    candidate_total = sum(
        len(generate_candidates(target, request.teachers, limit=request.triple_limit).triples)
        for target in request.targets
    )
    candidate_seconds = time.perf_counter() - candidate_started

    plan_started = time.perf_counter()
    first = planner.plan(request)
    plan_seconds = time.perf_counter() - plan_started

    second = planner.plan(request)

    peak_rss_mb = _peak_rss_mb()
    _report(
        Measurement(
            scenario="planner",
            dialect="none",
            targets=len(request.targets),
            teachers=len(request.teachers),
            assigned=len(first.assignments),
            diagnostics=len(first.diagnostics),
            candidates=candidate_total,
            nodes=first.nodes_visited,
            budget_exhausted=first.budget_exhausted,
            candidate_seconds=round(candidate_seconds, 2),
            plan_seconds=round(plan_seconds, 2),
            total_seconds=round(candidate_seconds + plan_seconds, 2),
            peak_rss_mb=peak_rss_mb,
            threshold_exceeded=(
                candidate_seconds + plan_seconds > MAX_SECONDS or peak_rss_mb > MAX_MEMORY_MB
            ),
        )
    )

    assert len(request.targets) == PEAK_TARGETS == 224
    assert len(request.teachers) == PEAK_TEACHERS == 60
    assert len(first.assignments) + len(first.diagnostics) == len(request.targets)
    assert first == second, "the planner must be deterministic for identical input"
    for assignment in first.assignments:
        teacher_ids = {member.teacher_id for member in assignment.members}
        assert len(teacher_ids) == 3
        assert {member.role.value for member in assignment.members} == {
            "PRESIDENT",
            "FIRST_VOCAL",
            "SECOND_VOCAL",
        }


def test_peak_call_through_api_on_sqlite(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del app
    client, headers, _ = superuser_client
    call = seed_peak_call(database, prefix=f"peak-{uuid4().hex[:6]}")

    measurement = _measure(
        "api",
        "sqlite",
        lambda: _post_peak_call(client, headers, call.call_id),
        targets=call.target_count,
        teachers=call.teacher_count,
    )

    assert call.target_count == PEAK_TARGETS
    assert measurement.assigned == PEAK_TARGETS
    assert measurement.diagnostics == 0


def _post_peak_call(client: TestClient, headers: dict[str, str], call_id: str):
    response = client.post(
        f"/api/v1/defence-calls/{call_id}/committee-runs",
        json={"scope": "CALL", "trigger": "MAIN"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "COMPLETED", body
    assert body["assigned_count"] == PEAK_TARGETS, body
    assert body["diagnostic_count"] == 0, body

    @dataclass(frozen=True)
    class _Result:
        assignments: list[object]
        diagnostics: list[object]
        candidate_count: int
        nodes_visited: int
        budget_exhausted: bool

    return _Result(
        assignments=body["committees"],
        diagnostics=body["diagnostics"],
        candidate_count=0,
        nodes_visited=0,
        budget_exhausted=False,
    )


def _fresh_postgres(tmp_path) -> tuple[Database, Settings]:
    assert POSTGRES_URL is not None
    engine = create_engine(POSTGRES_URL)
    with engine.begin() as connection:
        connection.exec_driver_sql("DROP SCHEMA public CASCADE")
        connection.exec_driver_sql("CREATE SCHEMA public")
    engine.dispose()
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", POSTGRES_URL)
    command.upgrade(config, "head")
    settings = Settings(
        environment="test",
        log_level="WARNING",
        database_url=POSTGRES_URL,
        runtime_dir=str(tmp_path / "runtime"),
        secret_key=SecretStr("postgres-load-test-secret"),
        web_origins="http://localhost:5173",
    )
    return Database(POSTGRES_URL), settings


def _authenticate(client: TestClient, database: Database, settings: Settings) -> dict[str, str]:
    bootstrap_superuser(
        database,
        settings,
        login_id="peak-admin",
        email=SUPERUSER_EMAIL,
        first_name="Peak",
        last_name="Administrator",
        password=PASSWORD,
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"login_id": "peak-admin", "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    headers = {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}
    changed = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": PASSWORD, "new_password": NEXT_PASSWORD},
        headers=headers,
    )
    assert changed.status_code == 200, changed.text
    setup = client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert setup.status_code == 200, setup.text
    enabled = client.post(
        "/api/v1/auth/mfa/enable",
        json={"code": pyotp.TOTP(str(setup.json()["secret"])).now()},
        headers=headers,
    )
    assert enabled.status_code == 200, enabled.text
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


@pytest.mark.skipif(
    not POSTGRES_URL,
    reason="TFEM_TEST_POSTGRES_URL is not configured",
)
def test_peak_call_through_api_on_postgres(tmp_path) -> None:
    if sys.platform == "win32":  # pragma: no cover - CI runs Linux
        pytest.skip("PostgreSQL load test requires a POSIX runner")
    database, settings = _fresh_postgres(tmp_path)
    try:
        call = seed_peak_call(database, prefix=f"pgpeak-{uuid4().hex[:6]}")
        with TestClient(create_app(settings)) as client:
            headers = _authenticate(client, database, settings)
            measurement = _measure(
                "api",
                "postgres",
                lambda: _post_peak_call(client, headers, call.call_id),
                targets=call.target_count,
                teachers=call.teacher_count,
            )
        assert call.target_count == PEAK_TARGETS
        assert measurement.assigned == PEAK_TARGETS
        assert measurement.diagnostics == 0
    finally:
        database.dispose()
