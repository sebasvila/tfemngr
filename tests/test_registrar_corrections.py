"""Registrar correction windows and uninscription."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.identity.roles import Role
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask
from backend.modules.theses.models import Thesis
from backend.platform.db import Database
from backend.shared.domain import RegistrarEventType, RegistrarTaskStatus, ThesisStatus
from tests.api import client_for, csrf_headers
from tests.support import create_account
from tests.test_enrolment_flow import _record_standing_eligibility, _setup


def _actions(client: TestClient, thesis_id: str) -> dict:
    response = client.get(f"/api/v1/registrar/theses/{thesis_id}/actions")
    assert response.status_code == 200, response.text
    return response.json()


def _uninscribe(client: TestClient, thesis_id: str, version: int, reason: str):
    return client.post(
        f"/api/v1/registrar/theses/{thesis_id}/uninscription",
        headers=csrf_headers(client),
        json={"reason": reason, "version": version},
    )


def _call_id(client: TestClient, term_id: str, code: str) -> str:
    response = client.get(f"/api/v1/terms/{term_id}/calls")
    assert response.status_code == 200, response.text
    return next(item["id"] for item in response.json()["items"] if item["code"] == code)


def test_uninscription_returns_thesis_to_pending_and_opens_a_new_task(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    _, _, thesis_id = _setup(admin, headers, database)
    actions = _actions(admin, thesis_id)
    assert actions["can_uninscribe"] is True

    response = _uninscribe(
        admin,
        thesis_id,
        actions["thesis_version"],
        "The inscription was recorded against the wrong thesis.",
    )
    assert response.status_code == 200, response.text
    assert response.json()["thesis_status"] == "PENDING_REGISTRAR_INSCRIPTION"
    assert response.json()["inscription_task"]["status"] == "PENDING"

    with database.read_session() as session:
        thesis = session.get(Thesis, thesis_id)
        assert thesis is not None
        assert thesis.status == ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value
        event = session.scalar(
            select(RegistrarEvent).where(
                RegistrarEvent.thesis_id == thesis_id,
                RegistrarEvent.event_type == RegistrarEventType.THESIS_INSCRIPTION_CORRECTED.value,
            )
        )
        assert event is not None
        assert event.notes == "The inscription was recorded against the wrong thesis."
        tasks = list(
            session.scalars(
                select(RegistrarTask).where(
                    RegistrarTask.thesis_id == thesis_id,
                    RegistrarTask.task_type == "THESIS_INSCRIPTION",
                )
            ).all()
        )
        assert [task.status for task in tasks].count(RegistrarTaskStatus.PENDING.value) == 1


def test_uninscription_blocks_when_eligibility_exists(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    _, _, thesis_id = _setup(admin, headers, database)
    _record_standing_eligibility(database, thesis_id)
    actions = _actions(admin, thesis_id)
    assert actions["can_uninscribe"] is False

    response = _uninscribe(
        admin,
        thesis_id,
        actions["thesis_version"],
        "Attempted correction after eligibility.",
    )
    assert response.status_code == 409, response.text


def test_uninscription_blocks_when_an_attempt_exists(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    term_id, ordinary_code, thesis_id = _setup(admin, headers, database)
    _record_standing_eligibility(database, thesis_id)
    call_id = _call_id(admin, term_id, ordinary_code)
    enrolled = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations",
        headers=headers,
        json={
            "term_id": term_id,
            "call_id": call_id,
            "enrolment_source": "ORDINARY",
            "enrolled_on": "2026-09-15",
            "external_reference": "CORRECTION-ENR-1",
        },
    )
    assert enrolled.status_code == 200, enrolled.text
    actions = _actions(admin, thesis_id)
    assert actions["can_uninscribe"] is False
    response = _uninscribe(
        admin,
        thesis_id,
        actions["thesis_version"],
        "Attempted correction after enrolment.",
    )
    assert response.status_code == 409, response.text


def test_eligibility_correction_blocks_after_an_attempt(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    term_id, ordinary_code, thesis_id = _setup(admin, headers, database)
    _record_standing_eligibility(database, thesis_id)
    call_id = _call_id(admin, term_id, ordinary_code)
    enrolled = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations",
        headers=headers,
        json={
            "term_id": term_id,
            "call_id": call_id,
            "enrolment_source": "ORDINARY",
            "enrolled_on": "2026-09-15",
            "external_reference": "CORRECTION-ENR-2",
        },
    )
    assert enrolled.status_code == 200, enrolled.text
    actions = _actions(admin, thesis_id)
    current = next(item for item in actions["eligibility"] if item["superseded_by_id"] is None)

    response = admin.post(
        f"/api/v1/registrar/theses/{thesis_id}/eligibility",
        headers=headers,
        json={
            "result": "NOT_ELIGIBLE",
            "reason_code": "ACADEMIC_STATE",
            "external_reference": "CORRECTION-ELIG-2",
            "decided_on": "2026-11-30",
            "supersedes_decision_id": current["id"],
            "correction_reason": "Late correction.",
        },
    )
    assert response.status_code == 409, response.text


def test_clerk_plain_cannot_correct_eligibility(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    _, _, thesis_id = _setup(admin, headers, database)
    _record_standing_eligibility(database, thesis_id)
    current = _actions(admin, thesis_id)["eligibility"][0]
    create_account(
        database,
        email="eligibility.clerk@example.com",
        password="Eligibility-Clerk-2026!Aa",
        roles=(Role.CLERK_PLAIN,),
    )
    with client_for(
        app,
        "eligibility.clerk@example.com",
        "Eligibility-Clerk-2026!Aa",
    ) as clerk:
        response = clerk.post(
            f"/api/v1/registrar/theses/{thesis_id}/eligibility",
            headers=csrf_headers(clerk),
            json={
                "result": "NOT_ELIGIBLE",
                "reason_code": "ACADEMIC_STATE",
                "external_reference": "CORRECTION-ELIG-CLERK",
                "decided_on": "2026-11-30",
                "supersedes_decision_id": current["id"],
                "correction_reason": "Plain clerk attempt.",
            },
        )
        assert response.status_code == 403, response.text


def test_clerk_plain_cannot_uninscribe(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    _, _, thesis_id = _setup(admin, headers, database)
    create_account(
        database,
        email="correction.clerk@example.com",
        password="Correction-Clerk-2026!Aa",
        roles=(Role.CLERK_PLAIN,),
    )
    with client_for(app, "correction.clerk@example.com", "Correction-Clerk-2026!Aa") as clerk:
        actions = _actions(clerk, thesis_id)
        assert actions["can_uninscribe"] is False
        response = _uninscribe(
            clerk,
            thesis_id,
            actions["thesis_version"],
            "Plain clerk attempt.",
        )
        assert response.status_code == 403, response.text
