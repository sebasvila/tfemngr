"""P2.8 end-to-end paths through scheduling for single and double degrees."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.modules.identity.roles import Role
from backend.modules.scheduling.service import SchedulingService
from backend.modules.scheduling.worker import SchedulingWorker
from backend.modules.theses.service import ThesisService
from backend.platform.db import Database
from tests.api import csrf_headers as csrf
from tests.api import login
from tests.support import create_account

PASSWORD = "P2.8-EndToEnd-2026!Aa"
FIXED_NOW = datetime(2026, 11, 16, 8, 0, tzinfo=ZoneInfo("Europe/Andorra"))


@pytest.fixture(autouse=True)
def fixed_e2e_now(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the fixed-date E2E reference data ahead of the evaluation clock."""

    monkeypatch.setattr(SchedulingService, "_now", lambda _self: FIXED_NOW)
    monkeypatch.setattr(
        "backend.modules.scheduling.execution.utc_now",
        lambda: FIXED_NOW.astimezone(UTC),
    )
    monkeypatch.setattr(ThesisService, "_today", lambda _self: FIXED_NOW.date())


def _post_json(
    client: TestClient,
    url: str,
    expected_status: int,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
) -> dict[str, Any]:
    response = client.post(url, headers=headers, json=payload)
    assert response.status_code == expected_status, response.text
    return response.json()


def _create_reference_data(
    admin: TestClient,
    headers: dict[str, str],
    *,
    prefix: str,
    with_additional_call: bool,
) -> dict[str, str]:
    degree = _post_json(
        admin,
        "/api/v1/degrees",
        201,
        headers=headers,
        payload={
            "code": f"{prefix}-DEG",
            "name": f"{prefix} degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    area = _post_json(
        admin,
        "/api/v1/knowledge-areas",
        201,
        headers=headers,
        payload={"code": f"{prefix}-AREA", "name": f"{prefix} area"},
    )
    year = _post_json(
        admin,
        "/api/v1/academic-years",
        201,
        headers=headers,
        payload={
            "code": f"{prefix}-YEAR",
            "name": f"{prefix} year",
            "starts_on": "2026-09-01",
            "ends_on": "2027-08-31",
        },
    )
    term = _post_json(
        admin,
        "/api/v1/terms",
        201,
        headers=headers,
        payload={
            "academic_year_id": year["id"],
            "code": f"{prefix}-T1",
            "name": f"{prefix} term",
            "sequence": 1,
            "starts_on": "2026-09-14",
            "ends_on": "2027-01-31",
            "inscription_deadline": "2026-11-30T23:59:00+00:00",
            "enrolment_opens_at": "2026-09-01T08:00:00+00:00",
            "enrolment_closes_at": "2026-09-30T23:59:00+00:00",
        },
    )
    ordinary = _post_json(
        admin,
        "/api/v1/defence-calls",
        201,
        headers=headers,
        payload={
            "term_id": term["id"],
            "code": f"{prefix}-ORD",
            "name": f"{prefix} ordinary call",
            "kind": "ORDINARY",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-18",
        },
    )
    room = _post_json(
        admin,
        "/api/v1/rooms",
        201,
        headers=headers,
        payload={
            "code": f"{prefix}-ROOM",
            "name": f"{prefix} room",
            "concurrent_defences": 1,
        },
    )
    result = {
        "degree_id": degree["id"],
        "area_id": area["id"],
        "year_id": year["id"],
        "term_id": term["id"],
        "ordinary_call_id": ordinary["id"],
        "room_id": room["id"],
    }
    if with_additional_call:
        additional = _post_json(
            admin,
            "/api/v1/defence-calls",
            201,
            headers=headers,
            payload={
                "term_id": term["id"],
                "code": f"{prefix}-ADD",
                "name": f"{prefix} additional call",
                "kind": "ADDITIONAL",
                "submission_deadline": "2027-01-10T23:59:00+00:00",
                "enrolment_opens_at": "2026-11-16T08:00:00+00:00",
                "enrolment_closes_at": "2027-01-09T23:59:00+00:00",
                "defence_starts_on": "2027-01-20",
                "defence_ends_on": "2027-01-31",
            },
        )
        result["additional_call_id"] = additional["id"]
    call_ids = [ordinary["id"]]
    if with_additional_call:
        call_ids.append(result["additional_call_id"])
    for call_id in call_ids:
        pattern = admin.post(
            f"/api/v1/defence-calls/{call_id}/slot-patterns",
            headers=headers,
            json={
                "start_time": "09:00:00",
                "end_time": "12:00:00",
                "slot_size_minutes": 60,
            },
        )
        assert pattern.status_code == 200, pattern.text
    return result


def _create_teacher(
    database: Database,
    admin: TestClient,
    headers: dict[str, str],
    *,
    email: str,
    degree_ids: list[str],
    area_ids: list[str],
) -> dict[str, Any]:
    create_account(
        database,
        email=email,
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )
    listing = admin.get("/api/v1/teachers", params={"search": email})
    assert listing.status_code == 200, listing.text
    teacher = next(item for item in listing.json()["items"] if item["email"] == email)
    updated = admin.patch(
        f"/api/v1/teachers/{teacher['id']}",
        headers=headers,
        json={
            "degree_ids": degree_ids,
            "area_ids": area_ids,
            "version": teacher["version"],
        },
    )
    assert updated.status_code == 200, updated.text
    return dict(updated.json())


def _create_student(
    database: Database,
    admin: TestClient,
    headers: dict[str, str],
    *,
    email: str,
    degree_id: str,
    registrar_user_id: str,
) -> dict[str, Any]:
    create_account(
        database,
        email=email,
        password=PASSWORD,
        roles=(Role.STUDENT,),
    )
    listing = admin.get("/api/v1/students", params={"search": email})
    assert listing.status_code == 200, listing.text
    student = next(item for item in listing.json()["items"] if item["email"] == email)
    updated = admin.patch(
        f"/api/v1/students/{student['id']}",
        headers=headers,
        json={
            "degree_id": degree_id,
            "registrar_user_id": registrar_user_id,
            "version": student["version"],
        },
    )
    assert updated.status_code == 200, updated.text
    return dict(updated.json())


def _create_inscribed_thesis(
    app: FastAPI,
    admin: TestClient,
    headers: dict[str, str],
    *,
    owner_email: str,
    student_email: str,
    degree_id: str,
    area_id: str,
    year_id: str,
    prefix: str,
    title: str,
) -> str:
    with TestClient(app) as owner_client:
        login(owner_client, owner_email, PASSWORD)
        topic = _post_json(
            owner_client,
            "/api/v1/topics",
            201,
            headers=csrf(owner_client),
            payload={
                "title": title,
                "abstract": f"{title} abstract.",
                "modality": "A",
                "main_area_id": area_id,
                "degree_ids": [degree_id],
            },
        )
        opened = owner_client.post(
            f"/api/v1/topics/{topic['id']}/open",
            headers=csrf(owner_client),
        )
        assert opened.status_code == 200, opened.text

    with TestClient(app) as student_client:
        login(student_client, student_email, PASSWORD)
        requested = student_client.post(
            f"/api/v1/topics/{topic['id']}/requests",
            headers=csrf(student_client),
        )
        assert requested.status_code == 201, requested.text
        request_id = requested.json()["id"]

    with TestClient(app) as owner_client:
        login(owner_client, owner_email, PASSWORD)
        accepted = owner_client.post(
            f"/api/v1/topic-requests/{request_id}/accept",
            headers=csrf(owner_client),
        )
        assert accepted.status_code == 200, accepted.text
        thesis_id = str(accepted.json()["id"])

    with TestClient(app) as student_client:
        login(student_client, student_email, PASSWORD)
        agreement = student_client.post(
            f"/api/v1/theses/{thesis_id}/agreement/accept",
            headers=csrf(student_client),
        )
        assert agreement.status_code == 200, agreement.text
        assert agreement.json()["status"] == "PENDING_REGISTRAR_INSCRIPTION"

    tasks = admin.get(
        "/api/v1/registrar/tasks",
        params={"status": "PENDING", "limit": 100},
    )
    assert tasks.status_code == 200, tasks.text
    task = next(
        item
        for item in tasks.json()["items"]
        if item["thesis_id"] == thesis_id and item["task_type"] == "THESIS_INSCRIPTION"
    )
    completed = _post_json(
        admin,
        f"/api/v1/registrar/tasks/{task['id']}/complete",
        200,
        headers=headers,
        payload={
            "outcome": "CONFIRMED",
            "academic_year_id": year_id,
            "external_reference": f"{prefix}-INSC",
            "version": task["version"],
        },
    )
    assert completed["thesis_status"] == "INSCRIBED"
    return thesis_id


def _record_eligibility(
    admin: TestClient,
    headers: dict[str, str],
    *,
    thesis_id: str,
    prefix: str,
) -> None:
    response = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/eligibility",
        headers=headers,
        json={
            "result": "ELIGIBLE",
            "external_reference": f"{prefix}-ELIG",
            "decided_on": "2026-09-10",
        },
    )
    assert response.status_code == 200, response.text


def _confirm_enrolment(
    admin: TestClient,
    headers: dict[str, str],
    *,
    thesis_id: str,
    term_id: str,
    call_id: str,
    source: str,
    enrolled_on: str,
    prefix: str,
    suffix: str,
) -> dict[str, Any]:
    response = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations",
        headers=headers,
        json={
            "term_id": term_id,
            "call_id": call_id,
            "enrolment_source": source,
            "enrolled_on": enrolled_on,
            "external_reference": f"{prefix}-{suffix}",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "ENROLLED"
    return dict(response.json())


def _run_scheduling(
    admin: TestClient,
    headers: dict[str, str],
    database: Database,
    *,
    call_id: str,
    room_id: str,
    payload: dict[str, Any],
    worker_id: str,
) -> dict[str, Any]:
    run = _post_json(
        admin,
        f"/api/v1/defence-calls/{call_id}/scheduling-runs",
        202,
        headers=headers,
        payload=payload,
    )
    worker = SchedulingWorker(database, worker_id=worker_id)
    execution = worker.process_next()
    assert execution is not None, "the worker did not execute the scheduling run"
    assert execution.run_id == run["id"]
    assert execution.status == "COMPLETED", execution
    assert execution.assigned_count == 1, execution
    assert execution.diagnostic_count == 0, execution

    detail = admin.get(f"/api/v1/scheduling-runs/{run['id']}")
    assert detail.status_code == 200, detail.text
    completed = dict(detail.json())
    assert completed["status"] == "COMPLETED"
    assert completed["target_count"] == 1
    assert completed["assigned_count"] == 1
    assert completed["diagnostic_count"] == 0
    assert len(completed["appointments"]) == 1
    appointment = completed["appointments"][0]
    assert appointment["state"] == "PROVISIONAL"
    assert appointment["pinned"] is False
    assert appointment["room_id"] == room_id

    confirmed = _post_json(
        admin,
        f"/api/v1/scheduling-runs/{run['id']}/confirm",
        200,
        headers=headers,
        payload={"version": completed["version"]},
    )
    assert len(confirmed["appointments"]) == 1
    confirmed_appointment = confirmed["appointments"][0]
    assert confirmed_appointment["id"] == appointment["id"]
    assert confirmed_appointment["state"] == "CONFIRMED"
    assert confirmed_appointment["pinned"] is True
    assert confirmed_appointment["confirmed_at"] is not None
    return dict(confirmed_appointment)


def _student_appointments(
    app: FastAPI,
    email: str,
) -> list[dict[str, Any]]:
    with TestClient(app) as client:
        login(client, email, PASSWORD)
        response = client.get("/api/v1/me/defence-appointments")
        assert response.status_code == 200, response.text
        body = response.json()
        return list(body["items"])


def test_single_degree_end_to_end_through_scheduling(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    prefix = "SINGLE"
    reference = _create_reference_data(
        admin,
        headers,
        prefix=prefix,
        with_additional_call=False,
    )
    degree_id = reference["degree_id"]
    area_id = reference["area_id"]

    owner = _create_teacher(
        database,
        admin,
        headers,
        email="single.owner@example.com",
        degree_ids=[degree_id],
        area_ids=[area_id],
    )
    _create_teacher(
        database,
        admin,
        headers,
        email="single.member1@example.com",
        degree_ids=[degree_id],
        area_ids=[area_id],
    )
    _create_teacher(
        database,
        admin,
        headers,
        email="single.member2@example.com",
        degree_ids=[degree_id],
        area_ids=[area_id],
    )
    _create_teacher(
        database,
        admin,
        headers,
        email="single.vocal@example.com",
        degree_ids=[degree_id],
        area_ids=[],
    )
    student = _create_student(
        database,
        admin,
        headers,
        email="single.student@example.com",
        degree_id=degree_id,
        registrar_user_id="SINGLE-REG-1",
    )
    assert owner["degree_ids"] == [degree_id]
    assert student["degree_id"] == degree_id

    thesis_id = _create_inscribed_thesis(
        app,
        admin,
        headers,
        owner_email="single.owner@example.com",
        student_email="single.student@example.com",
        degree_id=degree_id,
        area_id=area_id,
        year_id=reference["year_id"],
        prefix=prefix,
        title="Single-degree E2E thesis",
    )
    _record_eligibility(admin, headers, thesis_id=thesis_id, prefix=prefix)
    attempt = _confirm_enrolment(
        admin,
        headers,
        thesis_id=thesis_id,
        term_id=reference["term_id"],
        call_id=reference["ordinary_call_id"],
        source="ORDINARY",
        enrolled_on="2026-09-15",
        prefix=prefix,
        suffix="ENR",
    )
    assert attempt["enrolment_source"] == "ORDINARY"

    committee_run = _post_json(
        admin,
        f"/api/v1/defence-calls/{reference['ordinary_call_id']}/committee-runs",
        201,
        headers=headers,
        payload={"scope": "CALL", "trigger": "MAIN"},
    )
    assert committee_run["status"] == "COMPLETED"
    assert committee_run["assigned_count"] == 1
    committee = committee_run["committees"][0]
    assert committee["attempt_id"] == attempt["id"]
    assert len(committee["members"]) == 3
    assert {member["role"] for member in committee["members"]} == {
        "PRESIDENT",
        "FIRST_VOCAL",
        "SECOND_VOCAL",
    }

    appointment = _run_scheduling(
        admin,
        headers,
        database,
        call_id=reference["ordinary_call_id"],
        room_id=reference["room_id"],
        payload={"scope": "CALL", "trigger": "MAIN"},
        worker_id="e2e-single",
    )
    assert appointment["attempt_id"] == attempt["id"]
    assert appointment["call_id"] == reference["ordinary_call_id"]
    assert appointment["committee_id"] == committee["id"]

    appointments = _student_appointments(app, "single.student@example.com")
    assert len(appointments) == 1
    assert appointments[0]["id"] == appointment["id"]
    assert appointments[0]["state"] == "CONFIRMED"
    assert appointments[0]["call_id"] == reference["ordinary_call_id"]


def test_ddst_additional_call_end_to_end_through_scheduling(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    prefix = "DDST"
    base_one = _post_json(
        admin,
        "/api/v1/degrees",
        201,
        headers=headers,
        payload={
            "code": "DDST-BASE1",
            "name": "DDST base one",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    base_two = _post_json(
        admin,
        "/api/v1/degrees",
        201,
        headers=headers,
        payload={
            "code": "DDST-BASE2",
            "name": "DDST base two",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    double = _post_json(
        admin,
        "/api/v1/degrees",
        201,
        headers=headers,
        payload={
            "code": "DDST-DOUBLE",
            "name": "DDST double degree",
            "level": "UNDERGRADUATE",
            "kind": "DOUBLE",
            "base_degree_ids": [base_one["id"], base_two["id"]],
        },
    )
    reference = _create_reference_data(
        admin,
        headers,
        prefix=prefix,
        with_additional_call=True,
    )
    area_id = reference["area_id"]

    _create_teacher(
        database,
        admin,
        headers,
        email="ddst.owner@example.com",
        degree_ids=[base_one["id"]],
        area_ids=[area_id],
    )
    _create_teacher(
        database,
        admin,
        headers,
        email="ddst.member1@example.com",
        degree_ids=[base_one["id"]],
        area_ids=[area_id],
    )
    _create_teacher(
        database,
        admin,
        headers,
        email="ddst.member2@example.com",
        degree_ids=[base_two["id"]],
        area_ids=[area_id],
    )
    _create_teacher(
        database,
        admin,
        headers,
        email="ddst.vocal@example.com",
        degree_ids=[base_one["id"]],
        area_ids=[],
    )
    _create_student(
        database,
        admin,
        headers,
        email="ddst.student@example.com",
        degree_id=double["id"],
        registrar_user_id="DDST-REG-1",
    )

    thesis_id = _create_inscribed_thesis(
        app,
        admin,
        headers,
        owner_email="ddst.owner@example.com",
        student_email="ddst.student@example.com",
        degree_id=double["id"],
        area_id=area_id,
        year_id=reference["year_id"],
        prefix=prefix,
        title="DDST E2E thesis",
    )
    _record_eligibility(admin, headers, thesis_id=thesis_id, prefix=prefix)
    ordinary_attempt = _confirm_enrolment(
        admin,
        headers,
        thesis_id=thesis_id,
        term_id=reference["term_id"],
        call_id=reference["ordinary_call_id"],
        source="ORDINARY",
        enrolled_on="2026-09-15",
        prefix=prefix,
        suffix="ENR-ORD",
    )

    ordinary_run = _post_json(
        admin,
        f"/api/v1/defence-calls/{reference['ordinary_call_id']}/committee-runs",
        201,
        headers=headers,
        payload={"scope": "CALL", "trigger": "MAIN"},
    )
    assert ordinary_run["status"] == "COMPLETED"
    assert ordinary_run["assigned_count"] == 1
    ordinary_committee = ordinary_run["committees"][0]
    assert ordinary_committee["attempt_id"] == ordinary_attempt["id"]
    base_ids = {base_one["id"], base_two["id"]}
    for member in ordinary_committee["members"]:
        if member["role"] in {"PRESIDENT", "FIRST_VOCAL"}:
            assert set(member["degree_ids"]) & base_ids
            assert double["id"] not in member["degree_ids"]

    cancelled = _post_json(
        admin,
        f"/api/v1/attempts/{ordinary_attempt['id']}/cancel",
        200,
        headers=headers,
        payload={
            "reason": "Moving to the additional call.",
            "version": ordinary_attempt["version"],
            "external_reference": f"{prefix}-CANCEL",
        },
    )
    assert cancelled["status"] == "CANCELLED"

    additional_attempt = _confirm_enrolment(
        admin,
        headers,
        thesis_id=thesis_id,
        term_id=reference["term_id"],
        call_id=reference["additional_call_id"],
        source="ADDITIONAL",
        enrolled_on="2026-12-07",
        prefix=prefix,
        suffix="ENR-ADD",
    )
    assert additional_attempt["enrolment_source"] == "ADDITIONAL"

    additional_run = _post_json(
        admin,
        f"/api/v1/defence-calls/{reference['additional_call_id']}/committee-runs",
        201,
        headers=headers,
        payload={
            "scope": "SINGLE_ATTEMPT",
            "trigger": "ADDITIONAL_CALL",
            "attempt_id": additional_attempt["id"],
        },
    )
    assert additional_run["status"] == "COMPLETED"
    assert additional_run["assigned_count"] == 1
    assert additional_run["reused_count"] == 1
    reused_committee = additional_run["committees"][0]
    assert reused_committee["attempt_id"] == additional_attempt["id"]
    assert reused_committee["reused_from_committee_id"] == ordinary_committee["id"]
    assert {(member["role"], member["teacher_id"]) for member in reused_committee["members"]} == {
        (member["role"], member["teacher_id"]) for member in ordinary_committee["members"]
    }

    appointment = _run_scheduling(
        admin,
        headers,
        database,
        call_id=reference["additional_call_id"],
        room_id=reference["room_id"],
        payload={
            "scope": "SINGLE_ATTEMPT",
            "trigger": "ADDITIONAL_CALL",
            "attempt_id": additional_attempt["id"],
        },
        worker_id="e2e-ddst-additional",
    )
    assert appointment["attempt_id"] == additional_attempt["id"]
    assert appointment["thesis_id"] == thesis_id
    assert appointment["call_id"] == reference["additional_call_id"]
    assert appointment["committee_id"] == reused_committee["id"]

    attempts = admin.get(f"/api/v1/theses/{thesis_id}/attempts")
    assert attempts.status_code == 200, attempts.text
    attempts_by_id = {item["id"]: item for item in attempts.json()["items"]}
    assert attempts_by_id[ordinary_attempt["id"]]["status"] == "CANCELLED"
    assert attempts_by_id[additional_attempt["id"]]["status"] == "ENROLLED"

    appointments = _student_appointments(app, "ddst.student@example.com")
    assert len(appointments) == 1
    assert appointments[0]["id"] == appointment["id"]
    assert appointments[0]["state"] == "CONFIRMED"
    assert appointments[0]["call_id"] == reference["additional_call_id"]
