"""P2.1 slice 2: rooms and per-call scheduling parameters."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.audit.models import AuditEvent
from backend.modules.identity.roles import Role
from backend.platform.db import Database
from tests.api import csrf_headers as csrf
from tests.api import login_with_mfa as login
from tests.support import create_account
from tests.test_reference_people import create_term, create_year

CLERK_PASSWORD = "Clerk-Horse-Battery-31"
PLAIN_CLERK_PASSWORD = "Clerk-Horse-Battery-32"


def _client_for(
    app: FastAPI,
    database: Database,
    *,
    email: str,
    password: str,
    roles: tuple[Role, ...],
) -> Iterator[TestClient]:
    create_account(database, email=email, password=password, roles=roles)
    with TestClient(app) as client:
        login(client, email, password)
        yield client


@pytest.fixture
def clerk_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    yield from _client_for(
        app,
        database,
        email="clerk-rooms@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )


@pytest.fixture
def plain_clerk_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    yield from _client_for(
        app,
        database,
        email="plain-clerk-rooms@example.com",
        password=PLAIN_CLERK_PASSWORD,
        roles=(Role.CLERK_PLAIN,),
    )


def test_room_crud_concurrency_and_authorization(
    clerk_client: TestClient,
    plain_clerk_client: TestClient,
) -> None:
    created = clerk_client.post(
        "/api/v1/rooms",
        json={
            "code": "AULA-1",
            "name": "Aula 1",
            "concurrent_defences": 2,
        },
        headers=csrf(clerk_client),
    )
    assert created.status_code == 201, created.text
    room = created.json()
    assert room["concurrent_defences"] == 2
    assert room["status"] == "ACTIVE"

    duplicate = clerk_client.post(
        "/api/v1/rooms",
        json={"code": "AULA-1", "name": "Duplicate"},
        headers=csrf(clerk_client),
    )
    assert duplicate.status_code == 409

    listed = plain_clerk_client.get("/api/v1/rooms")
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 1

    forbidden = plain_clerk_client.post(
        "/api/v1/rooms",
        json={"code": "AULA-2", "name": "Aula 2"},
        headers=csrf(plain_clerk_client),
    )
    assert forbidden.status_code == 403

    updated = clerk_client.patch(
        f"/api/v1/rooms/{room['id']}",
        json={"concurrent_defences": 3, "version": room["version"]},
        headers=csrf(clerk_client),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["concurrent_defences"] == 3
    assert updated.json()["version"] == 2

    invalid = clerk_client.patch(
        f"/api/v1/rooms/{room['id']}",
        json={"concurrent_defences": 0, "version": 2},
        headers=csrf(clerk_client),
    )
    assert invalid.status_code == 422


def test_per_call_scheduling_parameters(
    clerk_client: TestClient,
) -> None:
    year = create_year(clerk_client)
    term = create_term(clerk_client, year_id=str(year["id"]))

    created = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-ORD-PARAMS",
            "name": "Ordinary call with parameters",
            "kind": "ORDINARY",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-18",
            "consecutive_service_limit": 3,
            "max_simultaneous_defences": 4,
            "solver_time_limit_seconds": 120,
            "issue_cutoff_weeks": 4,
        },
        headers=csrf(clerk_client),
    )
    assert created.status_code == 201, created.text
    call = created.json()
    assert call["consecutive_service_limit"] == 3
    assert call["max_simultaneous_defences"] == 4
    assert call["solver_time_limit_seconds"] == 120
    assert call["issue_cutoff_weeks"] == 4
    assert call["issue_cutoff_date"] == "2026-11-03"

    defaulted = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-ADD-DEFAULT",
            "name": "Additional call with the default cutoff",
            "kind": "ADDITIONAL",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-18",
        },
        headers=csrf(clerk_client),
    )
    assert defaulted.status_code == 201, defaulted.text
    assert defaulted.json()["issue_cutoff_weeks"] == 2
    assert defaulted.json()["issue_cutoff_date"] == "2026-11-17"

    updated = clerk_client.patch(
        f"/api/v1/defence-calls/{call['id']}",
        json={
            "consecutive_service_limit": 5,
            "max_simultaneous_defences": None,
            "issue_cutoff_weeks": 1,
            "version": call["version"],
        },
        headers=csrf(clerk_client),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["consecutive_service_limit"] == 5
    assert updated.json()["max_simultaneous_defences"] is None
    assert updated.json()["issue_cutoff_weeks"] == 1
    assert updated.json()["issue_cutoff_date"] == "2026-11-24"

    for invalid_cutoff in (-1, 53):
        invalid = clerk_client.patch(
            f"/api/v1/defence-calls/{call['id']}",
            json={
                "issue_cutoff_weeks": invalid_cutoff,
                "version": updated.json()["version"],
            },
            headers=csrf(clerk_client),
        )
        assert invalid.status_code == 422, invalid.text

    reset = clerk_client.patch(
        f"/api/v1/defence-calls/{call['id']}",
        json={
            "issue_cutoff_weeks": None,
            "version": updated.json()["version"],
        },
        headers=csrf(clerk_client),
    )
    assert reset.status_code == 200, reset.text
    assert reset.json()["issue_cutoff_weeks"] == 2
    assert reset.json()["issue_cutoff_date"] == "2026-11-17"


def test_slot_pattern_generation_and_room_blackouts(
    clerk_client: TestClient,
    plain_clerk_client: TestClient,
) -> None:
    year = create_year(clerk_client)
    term = create_term(clerk_client, year_id=str(year["id"]))
    call = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-SLOTS",
            "name": "Slots call",
            "kind": "ORDINARY",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-03",
        },
        headers=csrf(clerk_client),
    ).json()
    room = clerk_client.post(
        "/api/v1/rooms",
        json={"code": "AULA-SLOTS", "name": "Slots room"},
        headers=csrf(clerk_client),
    ).json()

    forbidden_pattern = plain_clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/slot-patterns",
        json={
            "start_time": "09:00:00",
            "end_time": "11:00:00",
            "slot_size_minutes": 60,
        },
        headers=csrf(plain_clerk_client),
    )
    assert forbidden_pattern.status_code == 403

    pattern = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/slot-patterns",
        json={
            "start_time": "09:00:00",
            "end_time": "11:00:00",
            "slot_size_minutes": 60,
            "excluded_dates": ["2026-12-02"],
        },
        headers=csrf(clerk_client),
    )
    assert pattern.status_code == 200, pattern.text
    assert pattern.json()["excluded_dates"] == ["2026-12-02"]

    slots = clerk_client.get(f"/api/v1/defence-calls/{call['id']}/slots")
    assert slots.status_code == 200, slots.text
    assert slots.json()["total"] == 4
    assert [item["slot_date"] for item in slots.json()["items"]] == [
        "2026-12-01",
        "2026-12-01",
        "2026-12-03",
        "2026-12-03",
    ]

    filtered = clerk_client.get(
        f"/api/v1/defence-calls/{call['id']}/slots",
        params={"slot_date": "2026-12-03"},
    )
    assert filtered.status_code == 200, filtered.text
    assert filtered.json()["total"] == 2
    assert {item["slot_date"] for item in filtered.json()["items"]} == {"2026-12-03"}

    listed_by_plain = plain_clerk_client.get(f"/api/v1/defence-calls/{call['id']}/slots")
    assert listed_by_plain.status_code == 200, listed_by_plain.text

    slot_ids = [item["id"] for item in slots.json()["items"][:2]]
    forbidden_blackout = plain_clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/blackouts",
        json={
            "room_id": room["id"],
            "slot_ids": [slot_ids[0]],
            "reason": "Not allowed",
        },
        headers=csrf(plain_clerk_client),
    )
    assert forbidden_blackout.status_code == 403

    blackouts = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/blackouts",
        json={
            "room_id": room["id"],
            "slot_ids": slot_ids,
            "reason": "Room unavailable",
        },
        headers=csrf(clerk_client),
    )
    assert blackouts.status_code == 201, blackouts.text
    assert blackouts.json()["total"] == 2

    duplicate = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/blackouts",
        json={
            "room_id": room["id"],
            "slot_ids": [slot_ids[0]],
            "reason": "Duplicate",
        },
        headers=csrf(clerk_client),
    )
    assert duplicate.status_code == 409

    replaced = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/slot-patterns",
        json={
            "start_time": "09:00:00",
            "end_time": "11:00:00",
            "slot_size_minutes": 30,
            "excluded_dates": ["2026-12-02"],
        },
        headers=csrf(clerk_client),
    )
    assert replaced.status_code == 200, replaced.text
    assert replaced.json()["version"] == 2
    regenerated = clerk_client.get(f"/api/v1/defence-calls/{call['id']}/slots")
    assert regenerated.json()["total"] == 8
    blackouts_after = clerk_client.get(f"/api/v1/defence-calls/{call['id']}/blackouts")
    assert blackouts_after.json()["total"] == 0


def test_bulk_room_blackout_scopes_and_validation(
    clerk_client: TestClient,
) -> None:
    year = create_year(clerk_client)
    term = create_term(clerk_client, year_id=str(year["id"]))
    call = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-BULK",
            "name": "Bulk blackout call",
            "kind": "ORDINARY",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-03",
        },
        headers=csrf(clerk_client),
    ).json()
    empty_call = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-BULK-EMPTY",
            "name": "Empty bulk call",
            "kind": "ADDITIONAL",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-02",
        },
        headers=csrf(clerk_client),
    ).json()
    room = clerk_client.post(
        "/api/v1/rooms",
        json={"code": "AULA-BULK", "name": "Bulk room"},
        headers=csrf(clerk_client),
    ).json()
    pattern = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/slot-patterns",
        json={
            "start_time": "09:00:00",
            "end_time": "11:00:00",
            "slot_size_minutes": 60,
            "excluded_dates": ["2026-12-02"],
        },
        headers=csrf(clerk_client),
    )
    assert pattern.status_code == 200, pattern.text

    def post_blackout(body: dict[str, object], *, call_id: str = call["id"]):
        return clerk_client.post(
            f"/api/v1/defence-calls/{call_id}/blackouts",
            json=body,
            headers=csrf(clerk_client),
        )

    day = post_blackout(
        {
            "room_id": room["id"],
            "scope": "DAY",
            "slot_date": "2026-12-01",
            "reason": "Deep clean",
        }
    )
    assert day.status_code == 201, day.text
    assert day.json()["created"] == 2
    assert day.json()["already_blocked"] == 0
    assert day.json()["conflicted"] == 0
    assert day.json()["total"] == 2
    assert {item["slot_date"] for item in day.json()["items"]} == {"2026-12-01"}

    repeated_day = post_blackout(
        {
            "room_id": room["id"],
            "scope": "DAY",
            "slot_date": "2026-12-01",
            "reason": "Deep clean again",
        }
    )
    assert repeated_day.status_code == 201, repeated_day.text
    assert repeated_day.json()["created"] == 0
    assert repeated_day.json()["already_blocked"] == 2
    assert repeated_day.json()["conflicted"] == 0
    assert repeated_day.json()["items"] == []

    whole_call = post_blackout(
        {
            "room_id": room["id"],
            "scope": "CALL",
            "reason": "Works across the call",
        }
    )
    assert whole_call.status_code == 201, whole_call.text
    assert whole_call.json()["created"] == 2
    assert whole_call.json()["already_blocked"] == 2
    assert whole_call.json()["conflicted"] == 0
    assert {item["slot_date"] for item in whole_call.json()["items"]} == {"2026-12-03"}

    repeated_call = post_blackout(
        {
            "room_id": room["id"],
            "scope": "CALL",
            "reason": "Already covered",
        }
    )
    assert repeated_call.status_code == 201, repeated_call.text
    assert repeated_call.json()["created"] == 0
    assert repeated_call.json()["already_blocked"] == 4
    assert repeated_call.json()["conflicted"] == 0

    listed = clerk_client.get(f"/api/v1/defence-calls/{call['id']}/blackouts")
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 4

    invalid_bodies = [
        {"room_id": room["id"], "scope": "DAY", "reason": "Missing date"},
        {
            "room_id": room["id"],
            "scope": "DAY",
            "slot_date": "2026-12-01",
            "slot_ids": ["slot-1"],
            "reason": "Wrong fields",
        },
        {
            "room_id": room["id"],
            "scope": "CALL",
            "slot_date": "2026-12-01",
            "reason": "Wrong fields",
        },
        {
            "room_id": room["id"],
            "scope": "CALL",
            "slot_ids": ["slot-1"],
            "reason": "Wrong fields",
        },
        {"room_id": room["id"], "scope": "SLOTS", "reason": "Missing slots"},
        {
            "room_id": room["id"],
            "scope": "SLOTS",
            "slot_date": "2026-12-01",
            "slot_ids": ["slot-1"],
            "reason": "Wrong fields",
        },
    ]
    for body in invalid_bodies:
        invalid = post_blackout(body)
        assert invalid.status_code == 422, (body, invalid.text)

    excluded_date = post_blackout(
        {
            "room_id": room["id"],
            "scope": "DAY",
            "slot_date": "2026-12-02",
            "reason": "No slots",
        }
    )
    assert excluded_date.status_code == 422, excluded_date.text

    no_slots = post_blackout(
        {
            "room_id": room["id"],
            "scope": "CALL",
            "reason": "No slots",
        },
        call_id=empty_call["id"],
    )
    assert no_slots.status_code == 422, no_slots.text


def test_slot_pattern_validation_and_cross_call_blackouts(
    clerk_client: TestClient,
) -> None:
    year = create_year(clerk_client)
    term = create_term(clerk_client, year_id=str(year["id"]))
    payload = {
        "term_id": term["id"],
        "kind": "ORDINARY",
        "submission_deadline": "2026-11-15T23:59:00+00:00",
        "defence_starts_on": "2026-12-01",
        "defence_ends_on": "2026-12-02",
    }
    call = clerk_client.post(
        "/api/v1/defence-calls",
        json={**payload, "code": "T1-VALID-1", "name": "Validation call"},
        headers=csrf(clerk_client),
    ).json()
    other_call = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            **payload,
            "code": "T1-VALID-2",
            "name": "Other call",
            "kind": "ADDITIONAL",
        },
        headers=csrf(clerk_client),
    ).json()
    room = clerk_client.post(
        "/api/v1/rooms",
        json={"code": "AULA-VALID", "name": "Validation room"},
        headers=csrf(clerk_client),
    ).json()

    def save_pattern(body: dict[str, object]) -> object:
        return clerk_client.post(
            f"/api/v1/defence-calls/{call['id']}/slot-patterns",
            json=body,
            headers=csrf(clerk_client),
        )

    backwards = save_pattern(
        {
            "start_time": "11:00:00",
            "end_time": "09:00:00",
            "slot_size_minutes": 60,
        }
    )
    assert backwards.status_code == 422

    indivisible = save_pattern(
        {
            "start_time": "09:00:00",
            "end_time": "11:00:00",
            "slot_size_minutes": 45,
        }
    )
    assert indivisible.status_code == 422

    fully_excluded = save_pattern(
        {
            "start_time": "09:00:00",
            "end_time": "11:00:00",
            "slot_size_minutes": 60,
            "excluded_dates": ["2026-12-01", "2026-12-02"],
        }
    )
    assert fully_excluded.status_code == 422

    outside_period = save_pattern(
        {
            "start_time": "09:00:00",
            "end_time": "11:00:00",
            "slot_size_minutes": 60,
            "excluded_dates": ["2026-11-30"],
        }
    )
    assert outside_period.status_code == 422

    other_pattern = clerk_client.post(
        f"/api/v1/defence-calls/{other_call['id']}/slot-patterns",
        json={
            "start_time": "09:00:00",
            "end_time": "10:00:00",
            "slot_size_minutes": 60,
        },
        headers=csrf(clerk_client),
    )
    assert other_pattern.status_code == 200, other_pattern.text
    other_slots = clerk_client.get(f"/api/v1/defence-calls/{other_call['id']}/slots").json()[
        "items"
    ]
    assert other_slots

    cross_call = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/blackouts",
        json={
            "room_id": room["id"],
            "slot_ids": [other_slots[0]["id"]],
            "reason": "Wrong call",
        },
        headers=csrf(clerk_client),
    )
    assert cross_call.status_code == 422


def test_room_blackout_release_authorization_and_audit(
    clerk_client: TestClient,
    plain_clerk_client: TestClient,
    database: Database,
) -> None:
    year = create_year(clerk_client)
    term = create_term(clerk_client, year_id=str(year["id"]))
    call = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-RELEASE",
            "name": "Release call",
            "kind": "ORDINARY",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-02",
        },
        headers=csrf(clerk_client),
    ).json()
    other_call = clerk_client.post(
        "/api/v1/defence-calls",
        json={
            "term_id": term["id"],
            "code": "T1-RELEASE-2",
            "name": "Other release call",
            "kind": "ADDITIONAL",
            "submission_deadline": "2026-11-15T23:59:00+00:00",
            "defence_starts_on": "2026-12-01",
            "defence_ends_on": "2026-12-02",
        },
        headers=csrf(clerk_client),
    ).json()
    room = clerk_client.post(
        "/api/v1/rooms",
        json={"code": "AULA-RELEASE", "name": "Release room"},
        headers=csrf(clerk_client),
    ).json()
    pattern = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/slot-patterns",
        json={
            "start_time": "09:00:00",
            "end_time": "11:00:00",
            "slot_size_minutes": 60,
        },
        headers=csrf(clerk_client),
    )
    assert pattern.status_code == 200, pattern.text
    slots = clerk_client.get(f"/api/v1/defence-calls/{call['id']}/slots").json()["items"]
    slot_ids = [item["id"] for item in slots[:2]]

    created = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/blackouts",
        json={
            "room_id": room["id"],
            "slot_ids": slot_ids,
            "reason": "Room maintenance",
        },
        headers=csrf(clerk_client),
    )
    assert created.status_code == 201, created.text
    blackout_id = created.json()["items"][0]["id"]

    forbidden = plain_clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/blackouts/{blackout_id}/release",
        headers=csrf(plain_clerk_client),
    )
    assert forbidden.status_code == 403

    wrong_call = clerk_client.post(
        f"/api/v1/defence-calls/{other_call['id']}/blackouts/{blackout_id}/release",
        headers=csrf(clerk_client),
    )
    assert wrong_call.status_code == 404

    released = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/blackouts/{blackout_id}/release",
        headers=csrf(clerk_client),
    )
    assert released.status_code == 204, released.text
    listed = clerk_client.get(f"/api/v1/defence-calls/{call['id']}/blackouts")
    assert listed.json()["total"] == 1

    recreated = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/blackouts",
        json={
            "room_id": room["id"],
            "slot_ids": [slot_ids[0]],
            "reason": "Room maintenance again",
        },
        headers=csrf(clerk_client),
    )
    assert recreated.status_code == 201, recreated.text

    missing = clerk_client.post(
        f"/api/v1/defence-calls/{call['id']}/blackouts/{blackout_id}/release",
        headers=csrf(clerk_client),
    )
    assert missing.status_code == 404

    with database.read_session() as session:
        actions = set(session.scalars(select(AuditEvent.action)).all())
    assert "reference.room_blackout.released" in actions
