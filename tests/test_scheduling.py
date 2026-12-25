"""P2.6 slice 1: scheduling runs, schedules, and worker leases."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from backend.config import Settings
from backend.modules.audit.models import AuditEvent
from backend.modules.committees.models import (
    Committee,
    CommitteeMember,
    CommitteeReplacement,
)
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.roles import Role
from backend.modules.notifications.models import OutboxEvent
from backend.modules.oversight.service import CommitteeDefenceService
from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import (
    DefenceCall,
    DefenceSlot,
    DefenceSlotPattern,
    Degree,
    KnowledgeArea,
    Room,
    RoomBlackout,
    Term,
)
from backend.modules.registrar.models import RegistrarTask
from backend.modules.scheduling.execution import SchedulingExecutor
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.scheduling.planner import (
    CpSatSchedulingPlanner,
    SchedulingPlanRequest,
    SchedulingPlanResult,
)
from backend.modules.scheduling.policy import SCHEDULING_POLICY_VERSION
from backend.modules.scheduling.service import SchedulingService
from backend.modules.scheduling.worker import SchedulingWorker
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.modules.theses.service import ThesisService
from backend.platform.db import Database
from backend.platform.mail import MemoryEmailPort
from backend.shared.domain import (
    CommitteeStatus,
    DefenceAppointmentSource,
    DefenceAppointmentState,
    SchedulingRunStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
)
from backend.shared.time import utc_now
from tests.support import create_account
from tests.test_committees import (
    CLERK_ADMIN_EMAIL,
    COORDINATOR_EMAIL,
    EMPTY_COORDINATOR_EMAIL,
    MEMBER_EMAIL,
    PASSWORD,
    STUDENT_EMAIL,
    UNRELATED_TEACHER_EMAIL,
    VICE_EMAIL,
    CommitteeFixture,
    _attempt,
    _client,
    _seed,
    _thesis,
)
from worker.main import Worker


@dataclass(frozen=True)
class SchedulingFixture:
    committee: CommitteeFixture
    room_ids: tuple[str, str]
    slot_ids: tuple[str, ...]
    pattern_id: str


SCHEDULING_TEST_NOW = datetime(
    2026,
    11,
    16,
    8,
    0,
    tzinfo=ZoneInfo("Europe/Andorra"),
)


@pytest.fixture(autouse=True)
def fixed_scheduling_now(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the fixed-date scheduling fixture ahead of the evaluation clock."""

    monkeypatch.setattr(
        SchedulingService,
        "_now",
        lambda _self: SCHEDULING_TEST_NOW,
    )
    monkeypatch.setattr(
        "backend.modules.scheduling.execution.utc_now",
        lambda: SCHEDULING_TEST_NOW.astimezone(UTC),
    )
    monkeypatch.setattr(
        ThesisService,
        "_today",
        lambda _self: SCHEDULING_TEST_NOW.date(),
    )


def _add_scheduling_resources(
    database: Database,
    fixture: CommitteeFixture,
) -> SchedulingFixture:
    with database.write_session() as session:
        call = session.get(DefenceCall, fixture.current_call_id)
        attempt = session.get(ThesisAttempt, fixture.attempt_id)
        assert call is not None and attempt is not None
        rooms = [
            Room(code="SCH-A", name="Scheduling room A", concurrent_defences=1),
            Room(code="SCH-B", name="Scheduling room B", concurrent_defences=2),
        ]
        session.add_all(rooms)
        session.flush()
        pattern = DefenceSlotPattern(
            call_id=call.id,
            start_time=time(9),
            end_time=time(12),
            slot_size_minutes=60,
        )
        session.add(pattern)
        session.flush()
        slot_ids: list[str] = []
        for day_offset in (0, 1):
            slot_date = call.defence_starts_on + timedelta(days=day_offset)
            for hour in (9, 10, 11):
                slot = DefenceSlot(
                    call_id=call.id,
                    pattern_id=pattern.id,
                    slot_date=slot_date,
                    start_time=time(hour),
                    end_time=time(hour + 1),
                )
                session.add(slot)
                session.flush()
                slot_ids.append(slot.id)
        return SchedulingFixture(
            committee=fixture,
            room_ids=(rooms[0].id, rooms[1].id),
            slot_ids=tuple(slot_ids),
            pattern_id=pattern.id,
        )


@pytest.fixture
def bare_committee_fixture(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> CommitteeFixture:
    del superuser_client
    return _seed(database)


@pytest.fixture
def scheduling_fixture(
    database: Database,
    bare_committee_fixture: CommitteeFixture,
) -> SchedulingFixture:
    return _add_scheduling_resources(database, bare_committee_fixture)


def _create_appointment(
    database: Database,
    fixture: SchedulingFixture,
    *,
    state: DefenceAppointmentState,
    slot_index: int = 0,
    room_index: int = 0,
) -> str:
    with database.write_session() as session:
        appointment = DefenceAppointment(
            attempt_id=fixture.committee.attempt_id,
            committee_id=fixture.committee.committee_id,
            call_id=fixture.committee.current_call_id,
            slot_id=fixture.slot_ids[slot_index],
            room_id=fixture.room_ids[room_index],
            state=state.value,
            source=DefenceAppointmentSource.SCHEDULING_RUN.value,
            pinned=state is DefenceAppointmentState.CONFIRMED,
            confirmed_at=(utc_now() if state is DefenceAppointmentState.CONFIRMED else None),
        )
        session.add(appointment)
        session.flush()
        return appointment.id


def _appointment_version(database: Database, appointment_id: str) -> int:
    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        return appointment.version


def _add_slot(
    database: Database,
    fixture: SchedulingFixture,
    *,
    slot_date: date,
    start_time: time = time(9),
) -> str:
    with database.write_session() as session:
        slot = DefenceSlot(
            call_id=fixture.committee.current_call_id,
            pattern_id=fixture.pattern_id,
            slot_date=slot_date,
            start_time=start_time,
            end_time=time(start_time.hour + 1),
        )
        session.add(slot)
        session.flush()
        return slot.id


def _past_slot(
    database: Database,
    fixture: SchedulingFixture,
) -> str:
    return _add_slot(
        database,
        fixture,
        slot_date=SCHEDULING_TEST_NOW.date() - timedelta(days=1),
    )


def _create_run(
    client: TestClient,
    headers: dict[str, str],
    call_id: str,
    *,
    scope: str = "CALL",
    trigger: str = "MAIN",
    attempt_id: str | None = None,
) -> dict[str, object]:
    response = client.post(
        f"/api/v1/defence-calls/{call_id}/scheduling-runs",
        headers=headers,
        json={"scope": scope, "trigger": trigger, "attempt_id": attempt_id},
    )
    assert response.status_code == 202, response.text
    return response.json()


def test_scheduling_console_returns_initial_console_data(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del database
    admin, _, _ = superuser_client
    response = admin.get("/api/v1/scheduling-console")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["calls"]["items"]
    assert body["default_call_id"] in {item["id"] for item in body["calls"]["items"]}
    assert "rooms" in body
    assert body["runs"]["items"] == []
    assert body["appointments"]["items"] == []

    call_id = scheduling_fixture.committee.current_call_id
    with _client(app, COORDINATOR_EMAIL) as coordinator:
        denied = coordinator.get("/api/v1/scheduling-console")
        assert denied.status_code == 403, denied.text
    with _client(app, MEMBER_EMAIL) as teacher:
        denied = teacher.get("/api/v1/scheduling-console")
        assert denied.status_code == 403, denied.text
    assert call_id


def test_create_run_read_surfaces_and_duplicate_guard(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    assert body["status"] == "PENDING"
    assert body["solver_status"] is None
    assert body["scope"] == "CALL"
    assert body["trigger"] == "MAIN"
    assert body["policy_version"] == SCHEDULING_POLICY_VERSION
    assert body["target_count"] == 1
    assert body["assigned_count"] == 0
    assert body["appointments"] == []
    parameters = body["parameters"]
    assert parameters["consecutive_service_limit"] == 3
    assert parameters["solver_time_limit_seconds"] == 300
    assert parameters["solver_seed"] == 20261116
    assert parameters["max_simultaneous_defences"] is None
    assert parameters["objective_stages"][0] == "CHANGED_APPOINTMENTS"

    duplicate = admin.post(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/scheduling-runs",
        headers=headers,
        json={"scope": "CALL", "trigger": "MAIN"},
    )
    assert duplicate.status_code == 409, duplicate.text
    assert duplicate.json()["code"] == "SCHEDULING_RUN_IN_PROGRESS"

    detail = admin.get(f"/api/v1/scheduling-runs/{body['id']}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["id"] == body["id"]

    with _client(app, STUDENT_EMAIL) as student:
        assert student.get(f"/api/v1/scheduling-runs/{body['id']}").status_code == 403
    with _client(app, MEMBER_EMAIL) as teacher:
        assert teacher.get(f"/api/v1/scheduling-runs/{body['id']}").status_code == 403
    call_id = scheduling_fixture.committee.current_call_id
    with _client(app, COORDINATOR_EMAIL) as coordinator:
        for endpoint in (
            f"/api/v1/scheduling-runs/{body['id']}",
            f"/api/v1/defence-calls/{call_id}/scheduling-runs",
            f"/api/v1/defence-calls/{call_id}/appointments",
        ):
            denied = coordinator.get(endpoint)
            assert denied.status_code == 403, (endpoint, denied.text)
    with _client(app, VICE_EMAIL) as vice:
        for endpoint in (
            f"/api/v1/scheduling-runs/{body['id']}",
            f"/api/v1/defence-calls/{call_id}/scheduling-runs",
            f"/api/v1/defence-calls/{call_id}/appointments",
        ):
            denied = vice.get(endpoint)
            assert denied.status_code == 403, (endpoint, denied.text)

    with database.read_session() as session:
        run = session.get(SchedulingRun, body["id"])
        assert run is not None
        targets = json.loads(run.targets_json)
        assert targets == [
            {
                "attempt_id": scheduling_fixture.committee.attempt_id,
                "thesis_id": scheduling_fixture.committee.thesis_id,
            }
        ]
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "scheduling.run.requested",
                AuditEvent.entity_id == body["id"],
            )
        )
        assert audit is not None


def test_create_run_requires_configuration(
    bare_committee_fixture: CommitteeFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    response = admin.post(
        f"/api/v1/defence-calls/{bare_committee_fixture.current_call_id}/scheduling-runs",
        headers=headers,
        json={"scope": "CALL", "trigger": "MAIN"},
    )
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "SCHEDULING_CONFIGURATION"


def test_create_run_trigger_validation(
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    call_id = scheduling_fixture.committee.current_call_id
    attempt_id = scheduling_fixture.committee.attempt_id
    cases = [
        {"scope": "CALL", "trigger": "LATE_ENROLMENT"},
        {"scope": "CALL", "trigger": "MAIN", "attempt_id": attempt_id},
        {"scope": "SINGLE_ATTEMPT", "trigger": "LATE_ENROLMENT"},
        {"scope": "SINGLE_ATTEMPT", "trigger": "MAIN", "attempt_id": attempt_id},
        {
            "scope": "SINGLE_ATTEMPT",
            "trigger": "LATE_ENROLMENT",
            "attempt_id": attempt_id,
        },
        {
            "scope": "SINGLE_ATTEMPT",
            "trigger": "ADDITIONAL_CALL",
            "attempt_id": attempt_id,
        },
        {
            "scope": "SINGLE_ATTEMPT",
            "trigger": "LATE_ENROLMENT",
            "attempt_id": "00000000-0000-0000-0000-000000000000",
        },
    ]
    for payload in cases:
        response = admin.post(
            f"/api/v1/defence-calls/{call_id}/scheduling-runs",
            headers=headers,
            json=payload,
        )
        assert response.status_code == 422, (payload, response.text)
        assert response.json()["code"] == "SCHEDULING_TRIGGER_INVALID"


def test_target_selection_handles_confirmed_provisional_and_cancelled(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    call_id = scheduling_fixture.committee.current_call_id
    attempt_id = scheduling_fixture.committee.attempt_id

    confirmed_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    confirmed = admin.post(
        f"/api/v1/defence-calls/{call_id}/scheduling-runs",
        headers=headers,
        json={"scope": "CALL", "trigger": "MAIN"},
    )
    assert confirmed.status_code == 409, confirmed.text
    assert confirmed.json()["code"] == "SCHEDULING_NO_TARGETS"

    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        attempt.enrolment_source = ThesisAttemptEnrolmentSource.LATE_ORDINARY.value
    single = admin.post(
        f"/api/v1/defence-calls/{call_id}/scheduling-runs",
        headers=headers,
        json={
            "scope": "SINGLE_ATTEMPT",
            "trigger": "LATE_ENROLMENT",
            "attempt_id": attempt_id,
        },
    )
    assert single.status_code == 409, single.text
    assert single.json()["code"] == "SCHEDULING_NO_TARGETS"

    with database.write_session() as session:
        session.delete(session.get(DefenceAppointment, confirmed_id))

    provisional_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    assert provisional_id
    run = _create_run(admin, headers, call_id)
    with database.write_session() as session:
        session.delete(session.get(SchedulingRun, run["id"]))

    with database.write_session() as session:
        session.delete(session.get(DefenceAppointment, provisional_id))
        cancelled = DefenceAppointment(
            attempt_id=attempt_id,
            committee_id=scheduling_fixture.committee.committee_id,
            call_id=call_id,
            slot_id=scheduling_fixture.slot_ids[0],
            room_id=scheduling_fixture.room_ids[0],
            state=DefenceAppointmentState.CANCELLED.value,
            source=DefenceAppointmentSource.SCHEDULING_RUN.value,
            pinned=False,
            cancelled_at=utc_now(),
            cancel_reason="Cancelled for the target-selection test.",
        )
        session.add(cancelled)
    cancelled = admin.post(
        f"/api/v1/defence-calls/{call_id}/scheduling-runs",
        headers=headers,
        json={"scope": "CALL", "trigger": "MAIN"},
    )
    assert cancelled.status_code == 409, cancelled.text
    assert cancelled.json()["code"] == "SCHEDULING_NO_TARGETS"


def test_single_attempt_requires_active_committee(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, scheduling_fixture.committee.attempt_id)
        committee = session.get(Committee, scheduling_fixture.committee.committee_id)
        assert attempt is not None and committee is not None
        attempt.enrolment_source = ThesisAttemptEnrolmentSource.LATE_ORDINARY.value
        committee.status = CommitteeStatus.SUPERSEDED.value
    response = admin.post(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/scheduling-runs",
        headers=headers,
        json={
            "scope": "SINGLE_ATTEMPT",
            "trigger": "LATE_ENROLMENT",
            "attempt_id": scheduling_fixture.committee.attempt_id,
        },
    )
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "COMMITTEE_MISSING"


def test_call_schedule_object_access_and_provisional_visibility(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    call_id = scheduling_fixture.committee.current_call_id
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )

    staff = admin.get(f"/api/v1/defence-calls/{call_id}/appointments")
    assert staff.status_code == 200, staff.text
    assert staff.json()["total"] == 1
    assert staff.json()["items"][0]["state"] == "PROVISIONAL"

    with _client(app, MEMBER_EMAIL) as teacher:
        hidden = teacher.get(f"/api/v1/defence-calls/{call_id}/appointments")
        assert hidden.status_code == 200, hidden.text
        assert hidden.json()["total"] == 0
    with _client(app, STUDENT_EMAIL) as student:
        hidden = student.get(f"/api/v1/defence-calls/{call_id}/appointments")
        assert hidden.status_code == 200, hidden.text
        assert hidden.json()["total"] == 0
    with _client(app, UNRELATED_TEACHER_EMAIL) as unrelated:
        hidden = unrelated.get(f"/api/v1/defence-calls/{call_id}/appointments")
        assert hidden.status_code == 200, hidden.text
        assert hidden.json()["total"] == 0

    with database.write_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        appointment.state = DefenceAppointmentState.CONFIRMED.value
        appointment.pinned = True
        appointment.confirmed_at = utc_now()

    with _client(app, MEMBER_EMAIL) as teacher:
        visible = teacher.get(f"/api/v1/defence-calls/{call_id}/appointments")
        assert visible.status_code == 200, visible.text
        assert visible.json()["total"] == 1
        assert visible.json()["items"][0]["state"] == "CONFIRMED"
        filtered = teacher.get(
            f"/api/v1/defence-calls/{call_id}/appointments",
            params={"state": "PROVISIONAL"},
        )
        assert filtered.status_code == 200, filtered.text
        assert filtered.json()["total"] == 1
    with _client(app, STUDENT_EMAIL) as student:
        visible = student.get(f"/api/v1/defence-calls/{call_id}/appointments")
        assert visible.status_code == 200, visible.text
        assert visible.json()["total"] == 1
    with _client(app, UNRELATED_TEACHER_EMAIL) as unrelated:
        empty = unrelated.get(f"/api/v1/defence-calls/{call_id}/appointments")
        assert empty.status_code == 200, empty.text
        assert empty.json()["total"] == 0
        with database.write_session() as session:
            attempt = session.get(ThesisAttempt, scheduling_fixture.committee.attempt_id)
            unrelated_teacher = session.scalar(
                select(Teacher).where(Teacher.person.has(email=UNRELATED_TEACHER_EMAIL))
            )
            assert attempt is not None and unrelated_teacher is not None
            session.add(
                ThesisSupervisor(
                    thesis_id=attempt.thesis_id,
                    teacher_id=unrelated_teacher.id,
                    role="CO_ADVISOR",
                )
            )
        supervisor_visible = unrelated.get(f"/api/v1/defence-calls/{call_id}/appointments")
        assert supervisor_visible.status_code == 200, supervisor_visible.text
        assert supervisor_visible.json()["total"] == 1


def test_worker_claim_lease_and_retry_limit(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    worker = SchedulingWorker(database, worker_id="test-scheduler")

    claimed = worker.claim_next()
    assert claimed is not None and claimed.id == run_body["id"]
    assert worker.claim_next() is None

    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == SchedulingRunStatus.RUNNING.value
        assert run.claimed_by == "test-scheduler"
        assert run.attempts == 0
        assert run.lease_expires_at is not None

    assert worker.release_for_shutdown(run_body["id"])
    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == SchedulingRunStatus.PENDING.value
        assert run.claimed_by is None
        assert run.attempts == 0

    for expected_attempts in (1, 2):
        assert worker.claim_next() is not None
        with database.write_session() as session:
            session.execute(
                update(SchedulingRun)
                .where(SchedulingRun.id == run_body["id"])
                .values(lease_expires_at=utc_now() - timedelta(seconds=1))
            )
        assert worker.recover_expired() == 1
        with database.read_session() as session:
            run = session.get(SchedulingRun, run_body["id"])
            assert run is not None
            assert run.status == SchedulingRunStatus.PENDING.value
            assert run.attempts == expected_attempts

    assert worker.claim_next() is not None
    with database.write_session() as session:
        session.execute(
            update(SchedulingRun)
            .where(SchedulingRun.id == run_body["id"])
            .values(lease_expires_at=utc_now() - timedelta(seconds=1))
        )
    assert worker.recover_expired() == 1
    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == SchedulingRunStatus.FAILED.value
        assert run.error_code == "LEASE_EXPIRED"
        assert run.attempts == 3
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert "scheduling.run.claimed" in actions
        assert "scheduling.run.failed" in actions
    assert worker.claim_next() is None


def test_worker_record_failure_retries_then_terminal(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    worker = SchedulingWorker(database, worker_id="failure-worker")

    assert worker.claim_next() is not None
    assert worker.record_failure(
        run_body["id"],
        error_code="MODEL_INVALID",
        error_message="Retry once.",
        retryable=True,
    )
    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == SchedulingRunStatus.PENDING.value
        assert run.attempts == 1
        assert run.error_code is None

    assert worker.claim_next() is not None
    assert worker.record_failure(
        run_body["id"],
        error_code="MODEL_INVALID",
        error_message="Stop here.",
        retryable=False,
    )
    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == SchedulingRunStatus.FAILED.value
        assert run.attempts == 2
        assert run.error_code == "MODEL_INVALID"
        assert run.error_message == "Stop here."


def test_active_run_and_appointment_are_unique_per_capacity_scope(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    with pytest.raises(IntegrityError), database.write_session() as session:
        session.add(
            SchedulingRun(
                call_id=scheduling_fixture.committee.current_call_id,
                term_id=scheduling_fixture.committee.current_term_id,
                scope="CALL",
                trigger="MAIN",
                status="PENDING",
                policy_version=SCHEDULING_POLICY_VERSION,
                parameters_json="{}",
                targets_json="[]",
                target_count=0,
                available_at=utc_now(),
                attempts=0,
                max_attempts=3,
            )
        )
    assert body["id"]

    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    assert appointment_id
    with pytest.raises(IntegrityError), database.write_session() as session:
        session.add(
            DefenceAppointment(
                attempt_id=scheduling_fixture.committee.attempt_id,
                committee_id=scheduling_fixture.committee.committee_id,
                call_id=scheduling_fixture.committee.current_call_id,
                slot_id=scheduling_fixture.slot_ids[1],
                room_id=scheduling_fixture.room_ids[1],
                state=DefenceAppointmentState.PROVISIONAL.value,
                source=DefenceAppointmentSource.SCHEDULING_RUN.value,
                pinned=False,
            )
        )


def test_worker_executes_a_complete_plan(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    worker = SchedulingWorker(database, worker_id="executor")
    result = worker.process_next()
    assert result is not None, "the worker did not execute the run"
    assert result.status == "COMPLETED", result
    assert result.assigned_count == 1

    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == "COMPLETED"
        assert run.solver_status in {"OPTIMAL", "FEASIBLE"}
        assert run.target_count == 1
        assert run.assigned_count == 1
        assert run.created_count == 1
        assert run.changed_count == 0
        assert run.diagnostic_count == 0
        assert run.input_fingerprint is not None
        assert json.loads(run.plan_snapshot_json)
        appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id,
            )
        )
        assert appointment is not None
        assert appointment.state == "PROVISIONAL"
        assert appointment.source == "SCHEDULING_RUN"
        assert appointment.run_id == run.id
        assert appointment.slot_id in scheduling_fixture.slot_ids
        assert appointment.room_id in scheduling_fixture.room_ids

    detail = admin.get(f"/api/v1/scheduling-runs/{run_body['id']}")
    assert detail.status_code == 200, detail.text
    assert len(detail.json()["appointments"]) == 1


def test_worker_preserves_unchanged_provisional_appointment(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    worker = SchedulingWorker(database, worker_id="preserve-worker")
    result = worker.process_next()
    assert result is not None and result.status == "COMPLETED"

    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.created_count == 0
        assert run.changed_count == 0
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == "PROVISIONAL"
        plan = json.loads(run.plan_snapshot_json)
        assert plan[0]["appointment_id"] == appointment_id
        assert plan[0]["changed"] is False


def test_worker_moves_provisional_when_its_slot_is_blacked_out(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    with database.write_session() as session:
        session.add(
            RoomBlackout(
                room_id=scheduling_fixture.room_ids[0],
                call_id=scheduling_fixture.committee.current_call_id,
                slot_id=scheduling_fixture.slot_ids[0],
                reason="Stale slot for the move test.",
            )
        )
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    worker = SchedulingWorker(database, worker_id="move-worker")
    result = worker.process_next()
    assert result is not None and result.status == "COMPLETED"

    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.changed_count == 1
        assert run.created_count == 1
        old = session.get(DefenceAppointment, appointment_id)
        assert old is not None
        assert old.state == "SUPERSEDED"
        assert old.superseded_by_id is not None
        successor = session.get(DefenceAppointment, old.superseded_by_id)
        assert successor is not None
        assert successor.state == "PROVISIONAL"
        assert (successor.slot_id, successor.room_id) != (
            scheduling_fixture.slot_ids[0],
            scheduling_fixture.room_ids[0],
        )


def test_infeasible_run_commits_no_appointment_and_creates_task(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    with database.write_session() as session:
        for slot_id in scheduling_fixture.slot_ids:
            for room_id in scheduling_fixture.room_ids:
                session.add(
                    RoomBlackout(
                        room_id=room_id,
                        call_id=scheduling_fixture.committee.current_call_id,
                        slot_id=slot_id,
                        reason="All slots unavailable for the infeasible test.",
                    )
                )
    worker = SchedulingWorker(database, worker_id="infeasible-worker")
    result = worker.process_next()
    assert result is not None
    assert result.status == "INFEASIBLE"
    assert result.assigned_count == 0
    assert result.diagnostic_count == 1

    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == "INFEASIBLE"
        assert run.solver_status == "INFEASIBLE"
        assert run.plan_snapshot_json == "[]"
        assert run.diagnostics_json
        assert (
            session.scalar(
                select(DefenceAppointment).where(
                    DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
                )
            )
            is None
        )
        task = session.scalar(
            select(RegistrarTask).where(RegistrarTask.dedupe_key == f"scheduling-run:{run.id}")
        )
        assert task is not None


class _MutatingPlanner:
    def __init__(
        self,
        database: Database,
        *,
        call_id: str,
        room_id: str,
        slot_id: str,
    ) -> None:
        self.database = database
        self.call_id = call_id
        self.room_id = room_id
        self.slot_id = slot_id
        self.inner = CpSatSchedulingPlanner()

    def plan(self, request: SchedulingPlanRequest) -> SchedulingPlanResult:
        result = self.inner.plan(request)
        with self.database.write_session() as session:
            session.add(
                RoomBlackout(
                    room_id=self.room_id,
                    call_id=self.call_id,
                    slot_id=self.slot_id,
                    reason="Mutation after the snapshot.",
                )
            )
        return result


def test_stale_snapshot_discards_the_plan_without_partial_commit(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    executor = SchedulingExecutor(
        database,
        planner=_MutatingPlanner(
            database,
            call_id=scheduling_fixture.committee.current_call_id,
            room_id=scheduling_fixture.room_ids[0],
            slot_id=scheduling_fixture.slot_ids[0],
        ),
    )
    worker = SchedulingWorker(database, worker_id="stale-worker", executor=executor)
    assert worker.process_next() is None

    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == "PENDING"
        assert run.attempts == 1
        assert run.error_code is None
        assert (
            session.scalar(
                select(DefenceAppointment).where(
                    DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
                )
            )
            is None
        )


def test_worker_process_once_executes_a_scheduling_run(
    database: Database,
    app_settings: Settings,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    tmp_path: Path,
) -> None:
    admin, headers, _ = superuser_client
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    settings = app_settings.model_copy(update={"runtime_dir": str(tmp_path)})
    worker = Worker(
        database,
        heartbeat_path=tmp_path / "worker-heartbeat",
        email_port=MemoryEmailPort(),
        app_settings=settings,
    )
    worker.process_once()
    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == "COMPLETED"


def test_confirm_individual_appointment_sends_notifications(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    version = _appointment_version(database, appointment_id)
    response = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/confirm",
        headers=headers,
        json={"version": version},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["state"] == "CONFIRMED"
    assert body["pinned"] is True
    assert body["confirmed_by_user_id"] is not None

    with database.read_session() as session:
        events = list(
            session.scalars(
                select(OutboxEvent).where(
                    OutboxEvent.aggregate_type == "defence_appointment",
                    OutboxEvent.aggregate_id == appointment_id,
                )
            ).all()
        )
        assert len(events) == 4
        assert {event.event_type for event in events} == {"notification.email.requested"}
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert "defence.appointment.confirmed" in actions


def test_bulk_confirm_run_is_atomic_and_notifies(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    assert SchedulingWorker(database, worker_id="bulk-run").process_next() is not None
    run = admin.get(f"/api/v1/scheduling-runs/{run_body['id']}")
    assert run.status_code == 200, run.text
    version = run.json()["version"]
    response = admin.post(
        f"/api/v1/scheduling-runs/{run_body['id']}/confirm",
        headers=headers,
        json={"version": version},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["appointments"]
    assert all(item["state"] == "CONFIRMED" for item in body["appointments"])
    with database.read_session() as session:
        appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
            )
        )
        assert appointment is not None and appointment.state == "CONFIRMED"
        events = session.scalars(
            select(OutboxEvent).where(
                OutboxEvent.aggregate_id == appointment.id,
            )
        ).all()
        assert len(events) == 4


def test_candidate_target_slots_filter_current_and_blackout_slots(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
        slot_index=0,
    )
    with database.write_session() as session:
        for room_id in scheduling_fixture.room_ids:
            session.add(
                RoomBlackout(
                    call_id=scheduling_fixture.committee.current_call_id,
                    room_id=room_id,
                    slot_id=scheduling_fixture.slot_ids[1],
                    reason="Candidate filter test.",
                )
            )

    response = admin.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots")
    assert response.status_code == 200, response.text
    ids = {item["id"] for item in response.json()["items"]}
    assert scheduling_fixture.slot_ids[0] not in ids
    assert scheduling_fixture.slot_ids[1] not in ids
    assert scheduling_fixture.slot_ids[2] in ids


def test_candidate_target_slots_filter_by_date_and_paginate(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
        slot_index=0,
    )

    response = admin.get(
        f"/api/v1/defence-appointments/{appointment_id}/target-slots",
        params={"limit": 1, "offset": 0},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["limit"] == 1
    assert body["offset"] == 0
    assert body["total"] >= len(body["items"])
    assert len(body["items"]) <= 1
    if body["items"]:
        first = body["items"][0]
        by_date = admin.get(
            f"/api/v1/defence-appointments/{appointment_id}/target-slots",
            params={"slot_date": first["slot_date"], "limit": 100},
        )
        assert by_date.status_code == 200, by_date.text
        date_body = by_date.json()
        assert date_body["total"] == len(date_body["items"])
        assert any(item["id"] == first["id"] for item in date_body["items"])
        assert all(item["slot_date"] == first["slot_date"] for item in date_body["items"])

    second_page = admin.get(
        f"/api/v1/defence-appointments/{appointment_id}/target-slots",
        params={"limit": 1, "offset": 1},
    )
    assert second_page.status_code == 200, second_page.text
    assert second_page.json()["offset"] == 1
    assert len(second_page.json()["items"]) <= 1


def test_candidate_target_slots_dates_without_candidates_return_empty(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
        slot_index=0,
    )
    response = admin.get(
        f"/api/v1/defence-appointments/{appointment_id}/target-slots",
        params={"slot_date": "1999-01-01"},
    )
    assert response.status_code == 200, response.text
    assert response.json() == {
        "items": [],
        "total": 0,
        "limit": 100,
        "offset": 0,
    }


def test_candidate_target_slots_exclude_past_slots(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
        slot_index=0,
    )
    past_slot_id = _past_slot(database, scheduling_fixture)

    response = admin.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots")
    assert response.status_code == 200, response.text
    ids = {item["id"] for item in response.json()["items"]}
    assert past_slot_id not in ids
    assert scheduling_fixture.slot_ids[1] in ids


def test_candidate_target_slots_allow_later_future_slot_today(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
        slot_index=0,
    )
    future_slot_id = _add_slot(
        database,
        scheduling_fixture,
        slot_date=SCHEDULING_TEST_NOW.date(),
        start_time=time(10, 30),
    )

    response = admin.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots")
    assert response.status_code == 200, response.text
    ids = {item["id"] for item in response.json()["items"]}
    assert future_slot_id in ids


def test_move_rejects_a_past_slot(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    past_slot_id = _past_slot(database, scheduling_fixture)

    response = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/move",
        headers=headers,
        json={
            "version": _appointment_version(database, appointment_id),
            "slot_id": past_slot_id,
            "reason": "Attempted move into the past.",
        },
    )
    assert response.status_code == 409, response.text
    body = response.json()
    assert body["code"] == "APPOINTMENT_CONSTRAINT_VIOLATED"
    assert {error["message"] for error in body["errors"]} == {"SLOT_PAST"}
    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == "PROVISIONAL"


def test_reschedule_rejects_a_past_slot(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    past_slot_id = _past_slot(database, scheduling_fixture)

    response = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/reschedule",
        headers=headers,
        json={
            "version": _appointment_version(database, appointment_id),
            "slot_id": past_slot_id,
            "reason": "Attempted reschedule into the past.",
        },
    )
    assert response.status_code == 409, response.text
    body = response.json()
    assert body["code"] == "APPOINTMENT_CONSTRAINT_VIOLATED"
    assert {error["message"] for error in body["errors"]} == {"SLOT_PAST"}
    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == "CONFIRMED"


def test_confirm_rejects_an_appointment_whose_slot_is_past(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    with database.write_session() as session:
        slot = session.get(DefenceSlot, scheduling_fixture.slot_ids[0])
        assert slot is not None
        slot.slot_date = SCHEDULING_TEST_NOW.date() - timedelta(days=1)

    response = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/confirm",
        headers=headers,
        json={"version": _appointment_version(database, appointment_id)},
    )
    assert response.status_code == 409, response.text
    body = response.json()
    assert body["code"] == "APPOINTMENT_STALE"
    assert {error["message"] for error in body["errors"]} == {"SLOT_PAST"}
    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == "PROVISIONAL"


def test_bulk_confirm_rejects_a_past_slot_atomically(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    assert SchedulingWorker(database, worker_id="past-bulk").process_next() is not None
    with database.write_session() as session:
        appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
            )
        )
        assert appointment is not None
        slot = session.get(DefenceSlot, appointment.slot_id)
        assert slot is not None
        slot.slot_date = SCHEDULING_TEST_NOW.date() - timedelta(days=1)
    run = admin.get(f"/api/v1/scheduling-runs/{run_body['id']}").json()
    response = admin.post(
        f"/api/v1/scheduling-runs/{run_body['id']}/confirm",
        headers=headers,
        json={"version": run["version"]},
    )
    assert response.status_code == 409, response.text
    body = response.json()
    assert body["code"] == "APPOINTMENT_STALE"
    assert {error["message"] for error in body["errors"]} == {"SLOT_PAST"}
    with database.read_session() as session:
        appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
            )
        )
        assert appointment is not None
        assert appointment.state == "PROVISIONAL"


def test_worker_excludes_past_slots_from_a_new_run(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    with database.write_session() as session:
        slot = session.get(DefenceSlot, scheduling_fixture.slot_ids[0])
        assert slot is not None
        slot.slot_date = SCHEDULING_TEST_NOW.date() - timedelta(days=1)
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    worker = SchedulingWorker(database, worker_id="past-run")
    result = worker.process_next()
    assert result is not None and result.status == "COMPLETED"
    with database.read_session() as session:
        appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
            )
        )
        assert appointment is not None
        assert appointment.slot_id != scheduling_fixture.slot_ids[0]
        assert appointment.slot_id in scheduling_fixture.slot_ids
    detail = admin.get(f"/api/v1/scheduling-runs/{run_body['id']}")
    assert detail.status_code == 200, detail.text


def test_candidate_target_slots_respect_confirmed_permissions(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
        slot_index=0,
    )
    assert (
        admin.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots").status_code == 200
    )
    with _client(app, CLERK_ADMIN_EMAIL) as clerk_admin:
        assert (
            clerk_admin.get(
                f"/api/v1/defence-appointments/{appointment_id}/target-slots"
            ).status_code
            == 200
        )
    with _client(app, COORDINATOR_EMAIL) as coordinator:
        denied = coordinator.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots")
        assert denied.status_code == 403, denied.text
    with _client(app, MEMBER_EMAIL) as teacher:
        denied = teacher.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots")
        assert denied.status_code == 403, denied.text
    with _client(app, STUDENT_EMAIL) as student:
        denied = student.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots")
        assert denied.status_code == 403, denied.text


def test_candidate_target_slots_respect_provisional_permissions(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
        slot_index=0,
    )
    assert (
        admin.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots").status_code == 200
    )
    with _client(app, CLERK_ADMIN_EMAIL) as clerk_admin:
        assert (
            clerk_admin.get(
                f"/api/v1/defence-appointments/{appointment_id}/target-slots"
            ).status_code
            == 200
        )
    with _client(app, COORDINATOR_EMAIL) as coordinator:
        denied = coordinator.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots")
        assert denied.status_code == 403, denied.text


def test_candidate_target_slots_reject_terminal_appointments(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    with database.write_session() as session:
        appointment = DefenceAppointment(
            attempt_id=scheduling_fixture.committee.attempt_id,
            committee_id=scheduling_fixture.committee.committee_id,
            call_id=scheduling_fixture.committee.current_call_id,
            slot_id=scheduling_fixture.slot_ids[0],
            room_id=scheduling_fixture.room_ids[0],
            state=DefenceAppointmentState.CANCELLED.value,
            source=DefenceAppointmentSource.SCHEDULING_RUN.value,
            pinned=False,
        )
        session.add(appointment)
        session.flush()
        appointment_id = appointment.id

    response = admin.get(f"/api/v1/defence-appointments/{appointment_id}/target-slots")
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "APPOINTMENT_TERMINAL"


def test_move_provisional_appointment_preserves_history_without_notification(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    version = _appointment_version(database, appointment_id)
    response = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/move",
        headers=headers,
        json={
            "version": version,
            "slot_id": scheduling_fixture.slot_ids[1],
            "reason": "Planning edit.",
        },
    )
    assert response.status_code == 200, response.text
    successor = response.json()
    assert successor["state"] == "PROVISIONAL"
    assert successor["source"] == "MANUAL_MOVE"
    assert successor["slot_id"] == scheduling_fixture.slot_ids[1]
    with database.read_session() as session:
        old = session.get(DefenceAppointment, appointment_id)
        assert old is not None
        assert old.state == "SUPERSEDED"
        assert old.superseded_by_id == successor["id"]
        events = session.scalars(
            select(OutboxEvent).where(OutboxEvent.aggregate_id == appointment_id)
        ).all()
        assert events == []
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert {"defence.appointment.moved", "defence.appointment.superseded"} <= actions


def test_reschedule_confirmed_appointment_notifies_and_keeps_history(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    version = _appointment_version(database, appointment_id)
    response = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/reschedule",
        headers=headers,
        json={
            "version": version,
            "slot_id": scheduling_fixture.slot_ids[1],
            "reason": "Room conflict.",
        },
    )
    assert response.status_code == 200, response.text
    successor = response.json()
    assert successor["state"] == "CONFIRMED"
    assert successor["source"] == "MANUAL_RESCHEDULE"
    assert successor["pinned"] is True
    with database.read_session() as session:
        old = session.get(DefenceAppointment, appointment_id)
        assert old is not None
        assert old.state == "SUPERSEDED"
        assert old.superseded_by_id == successor["id"]
        events = list(
            session.scalars(
                select(OutboxEvent).where(
                    OutboxEvent.aggregate_id == successor["id"],
                )
            ).all()
        )
        assert len(events) == 4
        assert {
            event.payload_json
            for event in events
            if "defence-appointment-rescheduled" in event.payload_json
        }
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert "defence.appointment.rescheduled" in actions


def test_cancel_provisional_and_confirmed_appointments(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    provisional_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    response = admin.post(
        f"/api/v1/defence-appointments/{provisional_id}/cancel",
        headers=headers,
        json={
            "version": _appointment_version(database, provisional_id),
            "reason": "Provisional plan changed.",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "CANCELLED"
    with database.read_session() as session:
        assert (
            session.scalar(select(OutboxEvent).where(OutboxEvent.aggregate_id == provisional_id))
            is None
        )

    confirmed_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
        slot_index=1,
    )
    response = admin.post(
        f"/api/v1/defence-appointments/{confirmed_id}/cancel",
        headers=headers,
        json={
            "version": _appointment_version(database, confirmed_id),
            "reason": "Defence called off.",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "CANCELLED"
    with database.read_session() as session:
        events = list(
            session.scalars(
                select(OutboxEvent).where(OutboxEvent.aggregate_id == confirmed_id)
            ).all()
        )
        assert len(events) == 4
        assert all("defence-appointment-cancelled" in event.payload_json for event in events)


def test_confirmation_rejects_stale_blackout_without_mutation(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    with database.write_session() as session:
        session.add(
            RoomBlackout(
                room_id=scheduling_fixture.room_ids[0],
                call_id=scheduling_fixture.committee.current_call_id,
                slot_id=scheduling_fixture.slot_ids[0],
                reason="Stale after planning.",
            )
        )
    response = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/confirm",
        headers=headers,
        json={"version": _appointment_version(database, appointment_id)},
    )
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "APPOINTMENT_STALE"
    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == "PROVISIONAL"
        assert (
            session.scalar(select(OutboxEvent).where(OutboxEvent.aggregate_id == appointment_id))
            is None
        )


def test_bulk_confirmation_rejects_stale_run_atomically(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    run_body = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    assert SchedulingWorker(database, worker_id="stale-bulk").process_next() is not None
    with database.write_session() as session:
        session.add(
            RoomBlackout(
                room_id=scheduling_fixture.room_ids[0],
                call_id=scheduling_fixture.committee.current_call_id,
                slot_id=scheduling_fixture.slot_ids[0],
                reason="Stale after planning.",
            )
        )
    run = admin.get(f"/api/v1/scheduling-runs/{run_body['id']}").json()
    response = admin.post(
        f"/api/v1/scheduling-runs/{run_body['id']}/confirm",
        headers=headers,
        json={"version": run["version"]},
    )
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "APPOINTMENT_STALE"
    with database.read_session() as session:
        appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
            )
        )
        assert appointment is not None
        assert appointment.state == "PROVISIONAL"


def test_plain_clerk_cannot_bulk_confirm_but_can_confirm_individually(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del superuser_client
    email = "scheduling.plain.clerk@example.com"
    create_account(
        database,
        email=email,
        password=PASSWORD,
        roles=(Role.CLERK_PLAIN,),
    )
    with _client(app, email) as clerk:
        headers = {"X-CSRF-Token": clerk.cookies["tfemngr_csrf"]}
        run_body = _create_run(
            clerk,
            headers,
            scheduling_fixture.committee.current_call_id,
        )
        assert SchedulingWorker(database, worker_id="clerk-run").process_next() is not None
        run = clerk.get(f"/api/v1/scheduling-runs/{run_body['id']}")
        assert run.status_code == 200, run.text
        bulk = clerk.post(
            f"/api/v1/scheduling-runs/{run_body['id']}/confirm",
            headers=headers,
            json={"version": run.json()["version"]},
        )
        assert bulk.status_code == 403, bulk.text
        with database.read_session() as session:
            appointment = session.scalar(
                select(DefenceAppointment).where(
                    DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
                )
            )
            assert appointment is not None
        individual = clerk.post(
            f"/api/v1/defence-appointments/{appointment.id}/confirm",
            headers=headers,
            json={"version": appointment.version},
        )
        assert individual.status_code == 200, individual.text
        assert individual.json()["state"] == "CONFIRMED"
        confirmed = individual.json()
        cancel = clerk.post(
            f"/api/v1/defence-appointments/{confirmed['id']}/cancel",
            headers=headers,
            json={
                "version": confirmed["version"],
                "reason": "A plain clerk cannot cancel a firm appointment.",
            },
        )
        assert cancel.status_code == 403, cancel.text


def test_pre_scheduling_replacement_rejects_active_appointment(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    response = admin.post(
        f"/api/v1/committees/{scheduling_fixture.committee.committee_id}/replacements",
        headers=headers,
        json={
            "mode": "PRE_SCHEDULING",
            "scope": "FULL_COMMITTEE",
            "reason": "A post-scheduling replacement is required.",
        },
    )
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "COMMITTEE_REPLACEMENT_REQUIRES_POST_SCHEDULING"


def test_confirmed_resources_are_locked(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    with database.read_session() as session:
        room = session.get(Room, scheduling_fixture.room_ids[0])
        call = session.get(DefenceCall, scheduling_fixture.committee.current_call_id)
        assert room is not None and call is not None
        room_version = room.version
        call_version = call.version
        call_start = call.defence_starts_on
        call_end = call.defence_ends_on
        submission_deadline = call.enrolment_closes_at.isoformat()

    blackout = admin.post(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/blackouts",
        headers=headers,
        json={
            "room_id": scheduling_fixture.room_ids[0],
            "slot_ids": [scheduling_fixture.slot_ids[0]],
            "reason": "Locked by a confirmed appointment.",
        },
    )
    assert blackout.status_code == 409, blackout.text
    assert blackout.json()["code"] == "BLACKOUT_CONFLICTS_CONFIRMED"

    bulk_day = admin.post(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/blackouts",
        headers=headers,
        json={
            "room_id": scheduling_fixture.room_ids[0],
            "scope": "DAY",
            "slot_date": call_start.isoformat(),
            "reason": "Block the rest of the day.",
        },
    )
    assert bulk_day.status_code == 201, bulk_day.text
    assert bulk_day.json()["created"] == 2
    assert bulk_day.json()["already_blocked"] == 0
    assert bulk_day.json()["conflicted"] == 1
    assert {item["slot_id"] for item in bulk_day.json()["items"]} == set(
        scheduling_fixture.slot_ids[1:3]
    )

    bulk_call = admin.post(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/blackouts",
        headers=headers,
        json={
            "room_id": scheduling_fixture.room_ids[0],
            "scope": "CALL",
            "reason": "Block every remaining free slot.",
        },
    )
    assert bulk_call.status_code == 201, bulk_call.text
    assert bulk_call.json()["created"] == 3
    assert bulk_call.json()["already_blocked"] == 2
    assert bulk_call.json()["conflicted"] == 1
    assert {item["slot_id"] for item in bulk_call.json()["items"]} == set(
        scheduling_fixture.slot_ids[3:6]
    )

    room_update = admin.patch(
        f"/api/v1/rooms/{scheduling_fixture.room_ids[0]}",
        headers=headers,
        json={"version": room_version, "status": "DISABLED"},
    )
    assert room_update.status_code == 409, room_update.text
    assert room_update.json()["code"] == "ROOM_IN_USE"

    k_update = admin.patch(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}",
        headers=headers,
        json={
            "version": call_version,
            "submission_deadline": submission_deadline,
            "consecutive_service_limit": 4,
        },
    )
    assert k_update.status_code == 409, k_update.text
    assert k_update.json()["code"] == "CALL_SCHEDULING_LOCKED"

    period_update = admin.patch(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}",
        headers=headers,
        json={
            "version": call_version,
            "submission_deadline": submission_deadline,
            "defence_ends_on": (call_end - timedelta(days=1)).isoformat(),
        },
    )
    assert period_update.status_code == 409, period_update.text
    assert period_update.json()["code"] == "CALL_SCHEDULING_LOCKED"

    pattern = admin.post(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/slot-patterns",
        headers=headers,
        json={
            "start_time": "09:00:00",
            "end_time": "12:00:00",
            "slot_size_minutes": 60,
        },
    )
    assert pattern.status_code == 409, pattern.text
    assert pattern.json()["code"] == "SLOT_PATTERN_LOCKED"


def test_invalid_appointment_transitions_fail_closed(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    confirmed_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    move = admin.post(
        f"/api/v1/defence-appointments/{confirmed_id}/move",
        headers=headers,
        json={
            "version": _appointment_version(database, confirmed_id),
            "slot_id": scheduling_fixture.slot_ids[1],
        },
    )
    assert move.status_code == 409, move.text
    assert move.json()["code"] == "APPOINTMENT_NOT_PROVISIONAL"
    with database.write_session() as session:
        appointment = session.get(DefenceAppointment, confirmed_id)
        assert appointment is not None
        appointment.state = DefenceAppointmentState.CANCELLED.value
        appointment.cancelled_at = utc_now()
        appointment.cancel_reason = "Released for the transition test."

    provisional_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
        slot_index=1,
    )
    reschedule = admin.post(
        f"/api/v1/defence-appointments/{provisional_id}/reschedule",
        headers=headers,
        json={
            "version": _appointment_version(database, provisional_id),
            "slot_id": scheduling_fixture.slot_ids[0],
            "reason": "Invalid transition.",
        },
    )
    assert reschedule.status_code == 409, reschedule.text
    assert reschedule.json()["code"] == "APPOINTMENT_NOT_CONFIRMED"

    with database.write_session() as session:
        appointment = session.get(DefenceAppointment, provisional_id)
        assert appointment is not None
        appointment.state = DefenceAppointmentState.CANCELLED.value
        appointment.cancelled_at = utc_now()
        appointment.cancel_reason = "Terminal for the test."
    cancel = admin.post(
        f"/api/v1/defence-appointments/{provisional_id}/cancel",
        headers=headers,
        json={
            "version": _appointment_version(database, provisional_id),
            "reason": "Already terminal.",
        },
    )
    assert cancel.status_code == 409, cancel.text
    assert cancel.json()["code"] == "APPOINTMENT_TERMINAL"


def _committee_member_id(database: Database, fixture: SchedulingFixture) -> str:
    with database.read_session() as session:
        member = session.scalar(
            select(CommitteeMember)
            .where(
                CommitteeMember.committee_id == fixture.committee.committee_id,
                CommitteeMember.role == "SECOND_VOCAL",
            )
            .limit(1)
        )
        assert member is not None
        return member.id


def test_post_scheduling_replacement_mode_and_appointment_link(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )

    requested = admin.post(
        f"/api/v1/committees/{scheduling_fixture.committee.committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "reason": "The confirmed defence needs a new second vocal.",
        },
    )
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "COMPLETED"
    assert body["mode"] == "POST_SCHEDULING_FIXED"
    assert body["old_appointment_id"] == appointment_id
    assert body["new_appointment_id"] is not None
    assert body["new_committee_id"] is not None
    assert body["completed_at"] is not None

    read = admin.get(f"/api/v1/committee-replacements/{body['id']}")
    assert read.status_code == 200, read.text
    assert read.json()["old_appointment_id"] == appointment_id
    assert read.json()["completed_at"] is not None


def test_post_scheduling_replacement_mode_guards(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    replacement_member_id = _committee_member_id(database, scheduling_fixture)

    no_appointment = admin.post(
        f"/api/v1/committees/{scheduling_fixture.committee.committee_id}/replacements",
        headers=headers,
        json={
            "mode": "POST_SCHEDULING_FIXED",
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "reason": "No defence is scheduled yet.",
        },
    )
    assert no_appointment.status_code == 422, no_appointment.text
    assert no_appointment.json()["code"] == "VALIDATION_ERROR"

    _create_run(admin, headers, scheduling_fixture.committee.current_call_id)
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    pre_scheduling = admin.post(
        f"/api/v1/committees/{scheduling_fixture.committee.committee_id}/replacements",
        headers=headers,
        json={
            "mode": "PRE_SCHEDULING",
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "reason": "A defence is already scheduled.",
        },
    )
    assert pre_scheduling.status_code == 409, pre_scheduling.text
    assert pre_scheduling.json()["code"] == "COMMITTEE_REPLACEMENT_REQUIRES_POST_SCHEDULING"
    assert appointment_id

    during_run = admin.post(
        f"/api/v1/committees/{scheduling_fixture.committee.committee_id}/replacements",
        headers=headers,
        json={
            "mode": "POST_SCHEDULING_FIXED",
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "reason": "A scheduling run is active.",
        },
    )
    assert during_run.status_code == 409, during_run.text
    assert during_run.json()["code"] == "SCHEDULING_RUN_IN_PROGRESS"


def test_fixed_post_scheduling_replacement_keeps_slot_and_room(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    with database.read_session() as session:
        old_appointment = session.get(DefenceAppointment, appointment_id)
        assert old_appointment is not None
        old_slot_id = old_appointment.slot_id
        old_room_id = old_appointment.room_id
        old_committee_id = old_appointment.committee_id
        old_member = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == old_committee_id,
                CommitteeMember.role == "SECOND_VOCAL",
            )
        )
        assert old_member is not None
        old_teacher_id = old_member.teacher_id

    requested = admin.post(
        f"/api/v1/committees/{old_committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "reason": "The confirmed defence needs a replacement.",
        },
    )
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "COMPLETED", body
    assert body["old_appointment_id"] == appointment_id
    assert body["new_appointment_id"] is not None
    assert body["new_committee_id"] is not None
    assert body["revalidation"]["slot_preserved"] is True
    assert body["revalidation"]["room_preserved"] is True
    assert body["revalidation"]["mode"] == "POST_SCHEDULING_FIXED"
    new_member = next(
        member for member in body["new_committee"]["members"] if member["role"] == "SECOND_VOCAL"
    )
    assert new_member["teacher_id"] != old_teacher_id

    with database.read_session() as session:
        old_committee = session.get(Committee, old_committee_id)
        assert old_committee is not None
        assert old_committee.status == "SUPERSEDED"
        assert old_committee.superseded_by_id == body["new_committee_id"]
        old = session.get(DefenceAppointment, appointment_id)
        assert old is not None
        assert old.state == "SUPERSEDED"
        assert old.superseded_by_id == body["new_appointment_id"]
        new = session.get(DefenceAppointment, body["new_appointment_id"])
        assert new is not None
        assert new.state == "CONFIRMED"
        assert new.pinned is True
        assert new.source == "REPLACEMENT"
        assert new.committee_id == body["new_committee_id"]
        assert new.slot_id == old_slot_id
        assert new.room_id == old_room_id
        assert new.confirmed_at is not None
        task = session.scalar(
            select(RegistrarTask).where(
                RegistrarTask.dedupe_key == f"committee-run:{body['run_id']}"
            )
        )
        assert task is None
        events = session.scalars(
            select(OutboxEvent).where(
                OutboxEvent.aggregate_type == "committee_replacement",
                OutboxEvent.aggregate_id == body["id"],
            )
        ).all()
        assert len(events) == 4
        payloads = [json.loads(event.payload_json) for event in events]
        assert {payload["template_key"] for payload in payloads} == {
            "defence-committee-replacement"
        }
        assert {payload["template_version"] for payload in payloads} == {1}
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert {
            "committee.replacement.requested",
            "committee.replacement.completed",
            "committee.superseded",
            "defence.appointment.superseded",
            "defence.appointment.created",
            "defence.appointment.replaced",
        } <= actions


def test_fixed_post_scheduling_replacement_without_candidate_creates_diagnostics(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        committee_id = appointment.committee_id
        president = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_id,
                CommitteeMember.role == "PRESIDENT",
            )
        )
        assert president is not None
        requested_teacher_id = president.teacher_id

    requested = admin.post(
        f"/api/v1/committees/{committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "requested_teacher_id": requested_teacher_id,
            "reason": "Request a member who is already serving.",
        },
    )
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "PENDING", body
    assert body["new_committee_id"] is None
    assert body["new_appointment_id"] is None
    assert body["diagnostics"]
    assert body["run_id"] is not None
    assert body["revalidation"]["old_appointment_id"] == appointment_id
    assert "REQUESTED_TEACHER_INELIGIBLE" in body["revalidation"]["blocking_rules"]

    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == "CONFIRMED"
        committee = session.get(Committee, committee_id)
        assert committee is not None
        assert committee.status == "ACTIVE"
        task = session.scalar(
            select(RegistrarTask).where(
                RegistrarTask.dedupe_key == f"committee-run:{body['run_id']}"
            )
        )
        assert task is not None


def test_fixed_post_scheduling_replacement_preserves_provisional_state(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        committee_id = appointment.committee_id

    requested = admin.post(
        f"/api/v1/committees/{committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "reason": "Replace the provisional committee.",
        },
    )
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "COMPLETED", body

    with database.read_session() as session:
        new = session.get(DefenceAppointment, body["new_appointment_id"])
        assert new is not None
        assert new.state == "PROVISIONAL"
        assert new.pinned is False
        assert new.confirmed_at is None
        assert new.source == "REPLACEMENT"
        events = session.scalars(
            select(OutboxEvent).where(
                OutboxEvent.aggregate_type == "committee_replacement",
                OutboxEvent.aggregate_id == body["id"],
            )
        ).all()
        assert events == []


def test_movable_post_scheduling_replacement_moves_only_affected_defence(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    create_account(
        database,
        email="scheduling.second.student@example.com",
        password=PASSWORD,
        roles=(Role.STUDENT,),
    )
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    with database.write_session() as session:
        first = session.get(DefenceAppointment, appointment_id)
        assert first is not None
        old_slot_id = first.slot_id
        old_room_id = first.room_id
        old_committee_id = first.committee_id
        attempt = session.get(ThesisAttempt, first.attempt_id)
        assert attempt is not None
        thesis = session.get(Thesis, attempt.thesis_id)
        student = session.scalar(
            select(Student).where(Student.person.has(email="scheduling.second.student@example.com"))
        )
        assert student is not None
        student.degree_id = thesis.degree_id
        degree = session.get(Degree, thesis.degree_id)
        area = session.get(KnowledgeArea, thesis.main_area_id)
        term = session.get(Term, attempt.term_id)
        call = session.get(DefenceCall, attempt.call_id)
        president = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == old_committee_id,
                CommitteeMember.role == "PRESIDENT",
            )
        )
        owner = session.get(Teacher, president.teacher_id)
        assert thesis is not None and student is not None and degree is not None
        assert area is not None and term is not None and call is not None
        assert president is not None and owner is not None
        second_thesis = _thesis(
            session,
            student=student,
            teacher=owner,
            degree=degree,
            area=area,
            reference="COM-THESIS-2",
        )
        second_attempt = _attempt(
            session,
            thesis=second_thesis,
            student=student,
            term=term,
            call=call,
            suffix="SECOND",
        )
        other = DefenceAppointment(
            attempt_id=second_attempt.id,
            committee_id=old_committee_id,
            call_id=call.id,
            slot_id=scheduling_fixture.slot_ids[2],
            room_id=scheduling_fixture.room_ids[0],
            state=DefenceAppointmentState.CONFIRMED.value,
            source=DefenceAppointmentSource.SCHEDULING_RUN.value,
            pinned=True,
            confirmed_at=utc_now(),
        )
        session.add(other)
        session.flush()
        other_id = other.id
        for room_id in scheduling_fixture.room_ids:
            session.add(
                RoomBlackout(
                    room_id=room_id,
                    call_id=call.id,
                    slot_id=old_slot_id,
                    reason="Force the movable replacement test.",
                )
            )

    requested = admin.post(
        f"/api/v1/committees/{old_committee_id}/replacements",
        headers=headers,
        json={
            "mode": "POST_SCHEDULING_MOVABLE",
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "reason": "The fixed slot no longer works for the committee.",
        },
    )
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "COMPLETED", body
    assert body["revalidation"]["slot_preserved"] is False
    assert body["revalidation"]["slot_id"] != old_slot_id

    with database.read_session() as session:
        new = session.get(DefenceAppointment, body["new_appointment_id"])
        assert new is not None
        assert new.slot_id != old_slot_id
        assert new.state == "CONFIRMED"
        other = session.get(DefenceAppointment, other_id)
        assert other is not None
        assert other.slot_id == scheduling_fixture.slot_ids[2]
        assert other.room_id == scheduling_fixture.room_ids[0]
        assert other.state == "CONFIRMED"
        assert other.superseded_by_id is None
        old = session.get(DefenceAppointment, appointment_id)
        assert old is not None
        assert old.state == "SUPERSEDED"
        assert old.room_id == old_room_id


def test_post_scheduling_replacement_retry_blocked_by_active_run(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        committee_id = appointment.committee_id
        president = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_id,
                CommitteeMember.role == "PRESIDENT",
            )
        )
        assert president is not None
        requested_teacher_id = president.teacher_id

    requested = admin.post(
        f"/api/v1/committees/{committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "requested_teacher_id": requested_teacher_id,
            "reason": "Create a pending replacement for the retry guard.",
        },
    )
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "PENDING", body

    with database.write_session() as session:
        session.add(
            SchedulingRun(
                call_id=scheduling_fixture.committee.current_call_id,
                term_id=scheduling_fixture.committee.current_term_id,
                scope="CALL",
                trigger="MAIN",
                status=SchedulingRunStatus.PENDING.value,
            )
        )

    retried = admin.post(
        f"/api/v1/committee-replacements/{body['id']}/retry",
        headers=headers,
        json={"version": body["version"]},
    )
    assert retried.status_code == 409, retried.text
    assert retried.json()["code"] == "SCHEDULING_RUN_IN_PROGRESS"

    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == "CONFIRMED"
        replacement_row = session.get(CommitteeReplacement, body["id"])
        assert replacement_row is not None
        assert replacement_row.status == "PENDING"


def test_retry_replacement_allows_fixed_to_movable_only(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        committee_id = appointment.committee_id
        president = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_id,
                CommitteeMember.role == "PRESIDENT",
            )
        )
        assert president is not None
        requested_teacher_id = president.teacher_id

    requested = admin.post(
        f"/api/v1/committees/{committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "requested_teacher_id": requested_teacher_id,
            "reason": "Create a fixed pending replacement.",
        },
    )
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "PENDING", body
    assert body["mode"] == "POST_SCHEDULING_FIXED"

    retried = admin.post(
        f"/api/v1/committee-replacements/{body['id']}/retry",
        headers=headers,
        json={
            "version": body["version"],
            "mode": "POST_SCHEDULING_MOVABLE",
        },
    )
    assert retried.status_code == 200, retried.text
    retried_body = retried.json()
    assert retried_body["status"] == "PENDING"
    assert retried_body["mode"] == "POST_SCHEDULING_MOVABLE"

    denied = admin.post(
        f"/api/v1/committee-replacements/{body['id']}/retry",
        headers=headers,
        json={
            "version": retried_body["version"],
            "mode": "POST_SCHEDULING_FIXED",
        },
    )
    assert denied.status_code == 409, denied.text
    assert denied.json()["code"] == "COMMITTEE_REPLACEMENT_MODE_CHANGE_NOT_ALLOWED"


def test_post_scheduling_replacement_reviewer_roles(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    vicedean_email = "committee.vicedean@example.com"
    clerkadmin_email = "committee.clerkadmin@example.com"
    create_account(
        database,
        email=vicedean_email,
        password=PASSWORD,
        roles=(Role.VICEDEAN,),
    )
    create_account(
        database,
        email=clerkadmin_email,
        password=PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    with database.read_session() as session:
        appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
            )
        )
        assert appointment is not None
        committee_id = appointment.committee_id
        president = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_id,
                CommitteeMember.role == "PRESIDENT",
            )
        )
        assert president is not None
        requested_teacher_id = president.teacher_id

    requested = admin.post(
        f"/api/v1/committees/{committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "requested_teacher_id": requested_teacher_id,
            "reason": "A pending replacement for the role matrix.",
        },
    )
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "PENDING", body

    with _client(app, vicedean_email) as vicedean:
        denied = vicedean.post(
            f"/api/v1/committee-replacements/{body['id']}/retry",
            headers={"X-CSRF-Token": vicedean.cookies["tfemngr_csrf"]},
            json={"version": body["version"]},
        )
        assert denied.status_code == 403, denied.text
        denied_create = vicedean.post(
            f"/api/v1/committees/{committee_id}/replacements",
            headers={"X-CSRF-Token": vicedean.cookies["tfemngr_csrf"]},
            json={
                "scope": "SINGLE_MEMBER",
                "replaced_committee_member_id": replacement_member_id,
                "reason": "A vice-dean cannot create an exceptional replacement.",
            },
        )
        assert denied_create.status_code == 403, denied_create.text

    with _client(app, clerkadmin_email) as clerk:
        retried = clerk.post(
            f"/api/v1/committee-replacements/{body['id']}/retry",
            headers={"X-CSRF-Token": clerk.cookies["tfemngr_csrf"]},
            json={"version": body["version"]},
        )
        assert retried.status_code == 200, retried.text
        assert retried.json()["status"] == "PENDING"
        not_found = clerk.post(
            "/api/v1/committees/00000000-0000-0000-0000-000000000000/replacements",
            headers={"X-CSRF-Token": clerk.cookies["tfemngr_csrf"]},
            json={
                "scope": "FULL_COMMITTEE",
                "reason": "Permission check for an exceptional replacement.",
            },
        )
        assert not_found.status_code == 404, not_found.text

    with _client(app, MEMBER_EMAIL) as teacher:
        denied = teacher.post(
            f"/api/v1/committee-replacements/{body['id']}/retry",
            headers={"X-CSRF-Token": teacher.cookies["tfemngr_csrf"]},
            json={"version": body["version"]},
        )
        assert denied.status_code == 403, denied.text


def test_my_committees_and_appointments_reads(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    thesis_detail = admin.get(f"/api/v1/theses/{scheduling_fixture.committee.thesis_id}")
    assert thesis_detail.status_code == 200, thesis_detail.text
    history = thesis_detail.json()["attempts"]
    attempt_history = next(
        entry for entry in history if entry["id"] == scheduling_fixture.committee.attempt_id
    )
    assert attempt_history["call_kind"] == "ORDINARY"
    assert attempt_history["appointments"][0]["id"] == appointment_id
    assert attempt_history["appointments"][0]["state"] == "CONFIRMED"

    with _client(app, MEMBER_EMAIL) as member:
        committees = member.get("/api/v1/me/committees")
        assert committees.status_code == 200, committees.text
        body = committees.json()
        assert body["total"] >= 1, body
        item = next(
            entry
            for entry in body["items"]
            if entry["committee_id"] == scheduling_fixture.committee.committee_id
        )
        assert item["role"] == "PRESIDENT"
        assert item["member_id"] is not None
        assert item["committee_status"] == "ACTIVE"
        assert item["student_name"]
        assert item["student_full_name"]
        assert item["modality"] in {"A", "B"}
        assert item["member_count"] >= 1
        assert [member["role"] for member in item["other_members"]] == [
            "FIRST_VOCAL",
            "SECOND_VOCAL",
        ]
        assert all(member["short_name"] for member in item["other_members"])
        assert all(member["full_name"] for member in item["other_members"])
        assert isinstance(item["is_past"], bool)
        assert item["appointment"]["id"] == appointment_id
        assert item["appointment"]["room_id"] == scheduling_fixture.room_ids[0]
        superseded = next(
            entry
            for entry in body["items"]
            if entry["committee_id"] == scheduling_fixture.committee.superseded_committee_id
        )
        assert superseded["appointment"] is None
        assert item["issue_cutoff_weeks"] == 2
        assert item["issue_window_open"] is False
        appointments = member.get("/api/v1/me/defence-appointments")
        assert appointments.status_code == 200, appointments.text
        appointment_body = appointments.json()
        assert appointment_body["total"] == 1, appointment_body
        assert appointment_body["items"][0]["id"] == appointment_id

    with _client(app, STUDENT_EMAIL) as student:
        committees = student.get("/api/v1/me/committees")
        assert committees.status_code == 200, committees.text
        body = committees.json()
        assert body["total"] >= 1, body
        item = next(
            entry
            for entry in body["items"]
            if entry["committee_id"] == scheduling_fixture.committee.committee_id
        )
        assert item["role"] is None
        assert item["member_id"] is None
        assert item["appointment"]["id"] == appointment_id
        superseded = next(
            entry
            for entry in body["items"]
            if entry["committee_id"] == scheduling_fixture.committee.superseded_committee_id
        )
        assert superseded["appointment"] is None
        appointments = student.get("/api/v1/me/defence-appointments")
        assert appointments.status_code == 200, appointments.text
        assert appointments.json()["total"] == 1

    with _client(app, UNRELATED_TEACHER_EMAIL) as unrelated:
        assert unrelated.get("/api/v1/me/committees").json()["total"] == 0
        assert unrelated.get("/api/v1/me/defence-appointments").json()["total"] == 0


def test_committee_defence_overview_and_history(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    create_account(
        database,
        email=EMPTY_COORDINATOR_EMAIL,
        password=PASSWORD,
        roles=(Role.DEGREE_COORDINATOR,),
    )
    thesis_id = scheduling_fixture.committee.thesis_id
    with _client(app, VICE_EMAIL) as vice:
        response = vice.get("/api/v1/tfe-overview/committee-defence")
        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["total"] == 1
        row = payload["items"][0]
        assert row["thesis_id"] == thesis_id
        assert row["term_code"] == "COM-T1"
        assert row["academic_year_code"] == "COM-2026"
        assert row["call_kind"] == "ORDINARY"
        assert len(row["committee"]["members"]) == 3
        assert row["appointment"]["id"] == appointment_id
        assert row["appointment"]["state"] == "CONFIRMED"
        assert payload["summary"]["committee_assigned"] == 1
        assert payload["summary"]["defence_scheduled"] == 1
        assert payload["summary"]["needs_attention"] == 0
        assert payload["degrees"]
        assert payload["calls"][0]["call_id"] == row["call_id"]

        filtered = vice.get(
            "/api/v1/tfe-overview/committee-defence",
            params={
                "committee": "ASSIGNED",
                "appointment": "CONFIRMED",
                "degree_id": row["degree_id"],
                "call_id": row["call_id"],
                "search": row["title"].split()[0],
            },
        )
        assert filtered.status_code == 200, filtered.text
        assert filtered.json()["total"] >= 1

        empty = vice.get(
            "/api/v1/tfe-overview/committee-defence",
            params={"committee": "NONE", "appointment": "NONE"},
        )
        assert empty.status_code == 200, empty.text
        assert empty.json()["total"] == 0
        assert empty.json()["summary"]["enrolled"] == 0

        history = vice.get(f"/api/v1/tfe-overview/committee-defence/{thesis_id}/history")
        assert history.status_code == 200, history.text
        history_payload = history.json()
        assert history_payload["thesis_id"] == thesis_id
        assert history_payload["committees"]
        assert history_payload["appointments"]
        assert any(item["id"] == appointment_id for item in history_payload["appointments"])

    with database.write_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        appointment.state = DefenceAppointmentState.PROVISIONAL.value

    with _client(app, VICE_EMAIL) as vice:
        provisional = vice.get(
            "/api/v1/tfe-overview/committee-defence",
            params={"appointment": "PROVISIONAL"},
        )
        assert provisional.status_code == 200, provisional.text
        assert provisional.json()["total"] == 1
        assert provisional.json()["items"][0]["appointment"]["state"] == "PROVISIONAL"

    with _client(app, COORDINATOR_EMAIL) as coordinator:
        response = coordinator.get("/api/v1/tfe-overview/committee-defence")
        assert response.status_code == 200, response.text
        assert response.json()["total"] == 1

    with _client(app, EMPTY_COORDINATOR_EMAIL) as empty_scope:
        response = empty_scope.get("/api/v1/tfe-overview/committee-defence")
        assert response.status_code == 200, response.text
        assert response.json()["total"] == 0
        assert response.json()["summary"]["enrolled"] == 0

    with _client(app, UNRELATED_TEACHER_EMAIL) as unrelated:
        response = unrelated.get("/api/v1/tfe-overview/committee-defence")
        assert response.status_code == 403, response.text
        history = unrelated.get(f"/api/v1/tfe-overview/committee-defence/{thesis_id}/history")
        assert history.status_code == 403, history.text


def test_committee_defence_filters_before_loading_context(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    captured_context_rows: list[int] = []
    original_context = CommitteeDefenceService._load_context

    def capture_context(self, session, theses):
        captured_context_rows.append(len(theses))
        return original_context(self, session, theses)

    monkeypatch.setattr(CommitteeDefenceService, "_load_context", capture_context)
    with _client(app, VICE_EMAIL) as vice:
        empty = vice.get(
            "/api/v1/tfe-overview/committee-defence",
            params={"search": "No matching thesis title"},
        )
        assert empty.status_code == 200, empty.text
        assert empty.json()["total"] == 0
        page = vice.get(
            "/api/v1/tfe-overview/committee-defence",
            params={"limit": 1},
        )
        assert page.status_code == 200, page.text
        assert page.json()["total"] == 1
        assert len(page.json()["items"]) == 1
    assert captured_context_rows == [0, 1]


def test_tfe_overview_reports_visible_state_and_committee(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    with _client(app, MEMBER_EMAIL) as member:
        response = member.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "MINE"},
        )
        assert response.status_code == 200, response.text
        item = next(
            entry
            for entry in response.json()["items"]
            if entry["id"] == scheduling_fixture.committee.thesis_id
        )
        assert item["visible_state"] == "SUBMISSION_PENDING"
        assert item["progress_visible"] is True
        assert item["call_kind"] == "ORDINARY"
        assert item["term_code"] == "COM-T1"
        assert item["term_name"] == "Committee term COM-T1"
        assert item["academic_year_code"] == "COM-2026"
        assert item["committee"] is not None
        assert item["committee"]["status"] == "ACTIVE"
        assert item["committee"]["member_count"] == 3
        assert item["defence"]["id"] == appointment_id
        assert item["defence"]["state"] == "CONFIRMED"

    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, scheduling_fixture.committee.attempt_id)
        assert attempt is not None
        attempt.status = ThesisAttemptStatus.DEFENDED.value
        slot = session.get(DefenceSlot, scheduling_fixture.slot_ids[0])
        assert slot is not None
        slot.slot_date = slot.slot_date - timedelta(days=1)

    with _client(app, MEMBER_EMAIL) as member:
        response = member.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "MINE"},
        )
        assert response.status_code == 200, response.text
        item = next(
            entry
            for entry in response.json()["items"]
            if entry["id"] == scheduling_fixture.committee.thesis_id
        )
        assert item["visible_state"] == "DEFENDED"
        assert item["progress_visible"] is True
        defended = member.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "MINE", "visible_state": "DEFENDED"},
        )
        assert defended.status_code == 200, defended.text
        assert defended.json()["total"] == 1
        pending_submission = member.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "MINE", "visible_state": "SUBMISSION_PENDING"},
        )
        assert pending_submission.status_code == 200, pending_submission.text
        assert pending_submission.json()["total"] == 0

    updated = admin.put(
        "/api/v1/admin/settings/defended-retention",
        headers=headers,
        json={"days": 0, "version": 1},
    )
    assert updated.status_code == 200, updated.text

    with _client(app, MEMBER_EMAIL) as member:
        response = member.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "MINE"},
        )
        assert response.status_code == 200, response.text
        item = next(
            entry
            for entry in response.json()["items"]
            if entry["id"] == scheduling_fixture.committee.thesis_id
        )
        assert item["visible_state"] == "DEFENDED"
        assert item["progress_visible"] is False


def test_my_schedule_hides_provisional_appointments(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del superuser_client
    _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    with _client(app, MEMBER_EMAIL) as member:
        committees = member.get("/api/v1/me/committees").json()
        assert all(item["appointment"] is None for item in committees["items"])
        appointments = member.get("/api/v1/me/defence-appointments").json()
        assert appointments["total"] == 0
    with _client(app, STUDENT_EMAIL) as student:
        assert all(
            item["appointment"] is None
            for item in student.get("/api/v1/me/committees").json()["items"]
        )
        assert student.get("/api/v1/me/defence-appointments").json()["total"] == 0


def test_scheduling_run_list_is_staff_only(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    run = _create_run(
        admin,
        headers,
        scheduling_fixture.committee.current_call_id,
    )
    listed = admin.get(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/scheduling-runs"
    )
    assert listed.status_code == 200, listed.text
    body = listed.json()
    assert body["total"] == 1, body
    assert body["items"][0]["id"] == run["id"]
    assert body["items"][0]["status"] == "PENDING"
    filtered = admin.get(
        f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/scheduling-runs",
        params={"status": "COMPLETED"},
    )
    assert filtered.json()["total"] == 0

    with _client(app, MEMBER_EMAIL) as member:
        denied = member.get(
            f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/scheduling-runs"
        )
        assert denied.status_code == 403, denied.text
    with _client(app, STUDENT_EMAIL) as student:
        denied = student.get(
            f"/api/v1/defence-calls/{scheduling_fixture.committee.current_call_id}/scheduling-runs"
        )
        assert denied.status_code == 403, denied.text
    assert database is not None


def test_post_scheduling_replacement_candidates_use_fixed_slot(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _, _ = superuser_client
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    with database.read_session() as session:
        replaced = session.get(CommitteeMember, replacement_member_id)
        assert replaced is not None
        current_teacher_ids = {
            member.teacher_id
            for member in session.scalars(
                select(CommitteeMember).where(
                    CommitteeMember.committee_id == scheduling_fixture.committee.committee_id
                )
            ).all()
        }

    response = admin.get(
        f"/api/v1/committees/{scheduling_fixture.committee.committee_id}/replacement-candidates",
        params={"replaced_member_id": replacement_member_id},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    candidate_ids = {item["teacher_id"] for item in body["items"]}
    assert body["total"] == len(body["items"])
    assert replaced.teacher_id not in candidate_ids
    assert candidate_ids.isdisjoint(current_teacher_ids)

    movable = admin.get(
        f"/api/v1/committees/{scheduling_fixture.committee.committee_id}/replacement-candidates",
        params={
            "replaced_member_id": replacement_member_id,
            "mode": "POST_SCHEDULING_MOVABLE",
        },
    )
    assert movable.status_code == 200, movable.text


def test_scheduling_run_excludes_expired_attempt_with_diagnostic(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    call_id = scheduling_fixture.committee.current_call_id
    run_body = _create_run(admin, headers, call_id)
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, scheduling_fixture.committee.attempt_id)
        assert attempt is not None
        attempt.status = ThesisAttemptStatus.EXPIRED.value
        session.flush()
    worker = SchedulingWorker(database, worker_id="expired-skip-worker")
    result = worker.process_next()
    assert result is not None
    assert result.status == "INFEASIBLE"
    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        assert run is not None
        assert run.status == "INFEASIBLE"
        diagnostics = json.loads(run.diagnostics_json)
        assert any(item["code"] == "ATTEMPT_NOT_SCHEDULABLE" for item in diagnostics)
        appointments = list(
            session.scalars(
                select(DefenceAppointment).where(
                    DefenceAppointment.attempt_id == scheduling_fixture.committee.attempt_id
                )
            ).all()
        )
        assert appointments == []
    no_targets = admin.post(
        f"/api/v1/defence-calls/{call_id}/scheduling-runs",
        headers=headers,
        json={"scope": "CALL", "trigger": "MAIN"},
    )
    assert no_targets.status_code == 409, no_targets.text
    assert no_targets.json()["code"] == "SCHEDULING_NO_TARGETS"
