"""Tests for the generic registrar task, item, and event bus."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from backend.modules.audit.models import AuditEvent
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask, RegistrarTaskItem
from backend.modules.registrar.service import (
    create_task_item_in_transaction,
    update_task_item_status,
)
from backend.platform.db import Database
from backend.shared.domain import (
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskItemStatus,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
)
from backend.shared.time import utc_now


def test_generic_task_items_are_read_in_task_detail(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client

    with database.write_session() as session:
        task = RegistrarTask(
            task_type=RegistrarTaskType.PEOPLE_IMPORT.value,
            status=RegistrarTaskStatus.PENDING.value,
            dedupe_key="csv-import:test-bus",
        )
        session.add(task)
        session.flush()
        item = create_task_item_in_transaction(
            session,
            task,
            item_type=RegistrarTaskItemType.STUDENT_ONBOARDING,
            external_reference="row-1",
            actor_user_id=None,
            request_id="test-bus-request",
            ip_address="127.0.0.1",
        )
        event = RegistrarEvent(
            task_id=task.id,
            item_id=item.id,
            event_type=RegistrarEventType.STUDENT_ONBOARDED.value,
            status=RegistrarEventStatus.APPLIED.value,
            external_reference="row-1",
            dedupe_key="csv:student-onboarding-v1:row-1",
            applied_at=utc_now(),
        )
        session.add(event)
        session.flush()
        update_task_item_status(
            session,
            item,
            status=RegistrarTaskItemStatus.APPLIED,
            event_id=event.id,
            actor_user_id=None,
            request_id="test-bus-request",
            ip_address="127.0.0.1",
        )
        task_id = task.id
        item_id = item.id
        event_id = event.id

    detail = admin.get(f"/api/v1/registrar/tasks/{task_id}")
    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert body["task_type"] == "PEOPLE_IMPORT"
    assert body["thesis_id"] is None
    assert body["thesis_status"] is None
    assert body["student_name"] is None
    assert body["title"] is None
    assert body["modality"] is None
    assert body["credits"] is None
    assert body["degree_code"] is None
    assert len(body["items"]) == 1
    assert body["items"][0]["id"] == item_id
    assert body["items"][0]["item_type"] == "STUDENT_ONBOARDING"
    assert body["items"][0]["status"] == "APPLIED"
    assert body["items"][0]["external_reference"] == "row-1"
    assert body["items"][0]["event_id"] == event_id
    assert len(body["events"]) == 1
    assert body["events"][0]["id"] == event_id
    assert body["events"][0]["item_id"] == item_id
    assert body["events"][0]["event_type"] == "STUDENT_ONBOARDED"
    assert body["events"][0]["thesis_id"] is None
    assert body["events"][0]["academic_year_id"] is None

    listing = admin.get("/api/v1/registrar/tasks")
    assert listing.status_code == 200, listing.text
    listed = next(row for row in listing.json()["items"] if row["id"] == task_id)
    assert listed["task_type"] == "PEOPLE_IMPORT"
    assert listed["thesis_id"] is None

    blocked = admin.post(
        f"/api/v1/registrar/tasks/{task_id}/complete",
        headers=headers,
        json={
            "outcome": "CONFIRMED",
            "academic_year_id": "any-year",
            "external_reference": "row-1",
            "version": 1,
        },
    )
    assert blocked.status_code == 409, blocked.text

    with database.read_session() as session:
        actions = set(
            session.scalars(
                select(AuditEvent.action).where(
                    AuditEvent.entity_type == "registrar_task_item",
                    AuditEvent.entity_id == item_id,
                )
            ).all()
        )
    assert actions == {
        "registrar.task_item.created",
        "registrar.task_item.status_changed",
    }


def test_task_item_creation_is_idempotent_by_external_reference(database: Database) -> None:
    with database.write_session() as session:
        task = RegistrarTask(
            task_type=RegistrarTaskType.ELIGIBILITY_IMPORT.value,
            status=RegistrarTaskStatus.PENDING.value,
            dedupe_key="csv-import:test-idempotent",
        )
        session.add(task)
        session.flush()
        first = create_task_item_in_transaction(
            session,
            task,
            item_type=RegistrarTaskItemType.ELIGIBILITY_RESULT,
            external_reference="same-row",
            actor_user_id=None,
            request_id=None,
            ip_address=None,
        )
        second = create_task_item_in_transaction(
            session,
            task,
            item_type=RegistrarTaskItemType.ELIGIBILITY_RESULT,
            external_reference="same-row",
            actor_user_id=None,
            request_id=None,
            ip_address=None,
        )
        assert second.id == first.id
        assert (
            session.scalar(
                select(func.count())
                .select_from(RegistrarTaskItem)
                .where(RegistrarTaskItem.task_id == task.id)
            )
            == 1
        )


def test_inscription_task_requires_thesis_fields(database: Database) -> None:
    with pytest.raises(IntegrityError), database.write_session() as session:
        session.add(
            RegistrarTask(
                task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
                status=RegistrarTaskStatus.PENDING.value,
                dedupe_key="thesis-inscription:missing-fields",
            )
        )
