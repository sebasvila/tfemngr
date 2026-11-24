"""Transactional outbox, worker dispatch, retry, and email tests for WP5."""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from threading import Thread
from typing import cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.exc import DatabaseError

from backend.config import Settings
from backend.modules.audit.models import AuditEvent
from backend.modules.audit.service import record_audit
from backend.modules.identity.roles import Permission, Role, permissions_for_roles
from backend.modules.notifications.contracts import EmailLocale
from backend.modules.notifications.dispatcher import OutboxDispatcher
from backend.modules.notifications.models import (
    DeliveryStatus,
    EmailDelivery,
    OutboxEvent,
    OutboxStatus,
)
from backend.modules.notifications.service import enqueue_email_in_transaction
from backend.modules.notifications.templates import (
    CO_ADVISOR_TOPIC_OPENED_TEMPLATE,
    COMMITTEE_ISSUE_DISMISSED_TEMPLATE,
    COMMITTEE_ISSUE_REPLACEMENT_FAILED_TEMPLATE,
    DEFENCE_APPOINTMENT_CANCELLED_TEMPLATE,
    DEFENCE_APPOINTMENT_CONFIRMED_TEMPLATE,
    DEFENCE_APPOINTMENT_RESCHEDULED_TEMPLATE,
    DEFENCE_COMMITTEE_REPLACEMENT_TEMPLATE,
    DEFENCE_COMMITTEE_REPLACEMENT_UNSCHEDULED_TEMPLATE,
    ELIGIBILITY_CONFIRMED_TEMPLATE,
    ELIGIBILITY_CORRECTION_TEMPLATE,
    EXTERNAL_ADVISOR_TOPIC_OPENED_TEMPLATE,
    REGISTRAR_REJECTED_TEMPLATE,
    TEST_MESSAGE_TEMPLATE,
    TEST_TEMPLATE_KEY,
    TEST_TEMPLATE_VERSION,
    THESIS_DRAFT_REJECTED_TEMPLATE,
    TOPIC_OPENED_TEMPLATE,
    TOPIC_REQUEST_ACCEPTED_TEMPLATE,
    TOPIC_REQUEST_ASSIGNED_OTHER_TEMPLATE,
    TOPIC_REQUEST_REOPENED_TEMPLATE,
    render_template,
)
from backend.modules.notifications.workflow import Recipient, notify
from backend.modules.reference.models import Degree
from backend.platform.db import Database
from backend.platform.mail import (
    EmailMessage,
    EmailSendResult,
    GoogleEducationEmailPort,
    MailpitEmailPort,
    MemoryEmailPort,
    build_email_port,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.time import utc_now
from tests.support import complete_mfa
from tests.support import create_account as create_profile_account
from worker.main import Worker

CLERK_PASSWORD = "Clerk-Horse-Battery-21"
TEACHER_PASSWORD = "Plain-Horse-Battery-22"
RECIPIENT = "test-recipient@example.com"


def create_account(
    database: Database,
    *,
    email: str,
    password: str,
    roles: tuple[Role, ...],
) -> str:
    return create_profile_account(
        database,
        email=email,
        password=password,
        roles=roles,
    )


def login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text
    if response.json().get("next_step") == "MFA_SETUP":
        complete_mfa(client)


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


@pytest.fixture
def clerk_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    create_account(
        database,
        email="clerk@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )
    with TestClient(app) as client:
        login(client, "clerk@example.com", CLERK_PASSWORD)
        yield client


@pytest.fixture
def plain_client(app: FastAPI, database: Database) -> Iterator[TestClient]:
    create_account(
        database,
        email="teacher@example.com",
        password=TEACHER_PASSWORD,
        roles=(Role.TEACHER,),
    )
    with TestClient(app) as client:
        login(client, "teacher@example.com", TEACHER_PASSWORD)
        yield client


@pytest.fixture
def outbox_settings(migrated_database_url: str) -> Settings:
    return Settings(
        environment="test",
        log_level="WARNING",
        database_url=migrated_database_url,
        secret_key=SecretStr("test-only-secret"),
        web_origins="http://localhost:5173",
        outbox_max_attempts=2,
        outbox_retry_base_seconds=5,
        outbox_retry_max_seconds=5,
        outbox_claim_lease_seconds=30,
        outbox_poll_interval_seconds=1,
        outbox_batch_size=10,
    )


def enqueue_test_event(
    database: Database,
    *,
    dedupe_key: str | None = None,
    max_attempts: int = 3,
    request_id: str | None = None,
) -> tuple[str, bool]:
    with database.write_session() as session:
        event, created = enqueue_email_in_transaction(
            session,
            recipient=RECIPIENT,
            locale=EmailLocale.CA,
            template_key=TEST_TEMPLATE_KEY,
            template_version=TEST_TEMPLATE_VERSION,
            variables={"recipient": RECIPIENT},
            dedupe_key=dedupe_key or f"test-email:{new_uuid7_str()}",
            max_attempts=max_attempts,
            request_id=request_id,
        )
        return event.id, created


def wait_for_sent(port: MemoryEmailPort, timeout: float = 4.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if port.sent:
            return True
        time.sleep(0.02)
    return False


def test_workflow_notification_never_targets_the_actor(database: Database) -> None:
    dedupe_key = f"self-notification:{new_uuid7_str()}"
    recipient = Recipient(
        person_id="actor-person",
        email=RECIPIENT,
        locale=EmailLocale.CA,
    )

    with database.write_session() as session:
        event = notify(
            session,
            recipient=recipient,
            template=TEST_MESSAGE_TEMPLATE,
            variables={},
            dedupe_key=dedupe_key,
            aggregate_type="test",
            aggregate_id="test-self-notification",
            request_id=None,
            exclude_person_id="actor-person",
        )
        assert event is None

    with database.read_session() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(OutboxEvent)
                .where(OutboxEvent.dedupe_key == dedupe_key)
            )
            == 0
        )


def test_enqueue_rolls_back_with_state_and_audit(database: Database) -> None:
    dedupe_key = f"rollback:{new_uuid7_str()}"

    with pytest.raises(RuntimeError, match="rollback"), database.write_session() as session:
        degree = Degree(code="ROLLBACK", name="Rolled back degree", level="MASTER")
        session.add(degree)
        session.flush()
        record_audit(
            session,
            action="reference.degree.created",
            entity_type="degree",
            entity_id=degree.id,
            after={"code": degree.code},
        )
        enqueue_email_in_transaction(
            session,
            recipient=RECIPIENT,
            locale=EmailLocale.CA,
            template_key=TEST_TEMPLATE_KEY,
            template_version=TEST_TEMPLATE_VERSION,
            variables={"recipient": RECIPIENT},
            dedupe_key=dedupe_key,
            max_attempts=3,
        )
        raise RuntimeError("rollback")

    with database.read_session() as session:
        assert session.scalar(select(func.count()).select_from(Degree)) == 0
        assert session.scalar(select(func.count()).select_from(AuditEvent)) == 0
        assert (
            session.scalar(
                select(func.count())
                .select_from(OutboxEvent)
                .where(OutboxEvent.dedupe_key == dedupe_key)
            )
            == 0
        )


def test_committed_state_and_audit_and_outbox_are_atomic(database: Database) -> None:
    dedupe_key = f"atomic:{new_uuid7_str()}"
    with database.write_session() as session:
        degree = Degree(code="ATOMIC", name="Atomic degree", level="UNDERGRADUATE")
        session.add(degree)
        session.flush()
        record_audit(
            session,
            action="reference.degree.created",
            entity_type="degree",
            entity_id=degree.id,
            after={"code": degree.code},
        )
        enqueue_email_in_transaction(
            session,
            recipient=RECIPIENT,
            locale=EmailLocale.CA,
            template_key=TEST_TEMPLATE_KEY,
            template_version=TEST_TEMPLATE_VERSION,
            variables={"recipient": RECIPIENT},
            dedupe_key=dedupe_key,
            max_attempts=3,
        )

    with database.read_session() as session:
        assert session.scalar(select(Degree).where(Degree.code == "ATOMIC")) is not None
        assert (
            session.scalar(select(AuditEvent).where(AuditEvent.entity_type == "degree")) is not None
        )
        assert (
            session.scalar(select(OutboxEvent).where(OutboxEvent.dedupe_key == dedupe_key))
            is not None
        )


def test_idle_outbox_poll_skips_the_write_claim(
    database: Database,
    outbox_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dispatcher = OutboxDispatcher(
        database,
        MemoryEmailPort(),
        outbox_settings,
        worker_id="worker-idle",
    )
    writes: list[str] = []
    original_write_session = database.write_session

    @contextmanager
    def counted_write_session() -> Iterator[object]:
        writes.append("write")
        with original_write_session() as session:
            yield session

    monkeypatch.setattr(database, "write_session", counted_write_session)
    summary = dispatcher.process_batch(now=utc_now())

    assert summary.claimed == 0
    assert writes == []


def test_retry_reuses_the_outbox_message_id(
    database: Database,
    outbox_settings: Settings,
) -> None:
    port = MemoryEmailPort(failures_remaining=1)
    event_id, _ = enqueue_test_event(database)
    dispatcher = OutboxDispatcher(
        database,
        port,
        outbox_settings,
        worker_id="worker-message-id",
    )
    now = utc_now()

    first = dispatcher.process_batch(now=now)
    second = dispatcher.process_batch(now=now + timedelta(seconds=6))

    assert first.failed == 1
    assert second.sent == 1
    assert len(port.attempts) == 2
    assert port.attempts[0].message_id == f"<{event_id}@example.test>"
    assert port.attempts[1].message_id == port.attempts[0].message_id


def test_duplicate_enqueue_and_replay_do_not_send_twice(
    database: Database,
    outbox_settings: Settings,
) -> None:
    port = MemoryEmailPort()
    dedupe_key = "test-email:duplicate"
    first_id, first_created = enqueue_test_event(
        database,
        dedupe_key=dedupe_key,
        max_attempts=3,
    )
    second_id, second_created = enqueue_test_event(
        database,
        dedupe_key=dedupe_key,
        max_attempts=3,
    )
    assert first_created is True
    assert second_created is False
    assert first_id == second_id
    with database.read_session() as session:
        assert session.scalar(select(func.count()).select_from(OutboxEvent)) == 1

    dispatcher = OutboxDispatcher(database, port, outbox_settings, worker_id="worker-test")
    now = utc_now()
    summary = dispatcher.process_batch(now=now)
    assert summary.sent == 1
    assert summary.deduplicated == 0
    assert len(port.sent) == 1
    assert port.sent[0].subject == "OficinaTFE — missatge de prova"
    assert "missatge de prova" in port.sent[0].text_body
    assert RECIPIENT in port.sent[0].text_body

    with database.write_session() as session:
        event = session.get(OutboxEvent, first_id)
        assert event is not None
        previous_attempts = event.attempts
        event.status = OutboxStatus.PENDING.value
        event.attempts = 0
        event.completed_at = None
        event.available_at = now
        session.flush()

    replay = dispatcher.process_batch(now=now + timedelta(seconds=1))
    assert replay.sent == 0
    assert replay.deduplicated == 1
    assert len(port.sent) == 1

    with database.read_session() as session:
        event = session.get(OutboxEvent, first_id)
        assert event is not None
        assert event.status == OutboxStatus.COMPLETED.value
        assert event.attempts == 1
        assert previous_attempts == 1
        assert session.scalar(select(func.count()).select_from(EmailDelivery)) == 1

    third = dispatcher.process_batch(now=now + timedelta(seconds=2))
    assert third.claimed == 0
    assert len(port.sent) == 1


def test_retry_backoff_dead_letter_api_and_manual_retry(
    database: Database,
    outbox_settings: Settings,
    clerk_client: TestClient,
) -> None:
    port = MemoryEmailPort(failures_remaining=2, failure_message="forced SMTP failure")
    event_id, _ = enqueue_test_event(database, max_attempts=2)
    dispatcher = OutboxDispatcher(database, port, outbox_settings, worker_id="worker-retry")
    now = utc_now()

    first = dispatcher.process_batch(now=now)
    assert first.failed == 1
    assert first.dead_lettered == 0
    with database.read_session() as session:
        event = session.get(OutboxEvent, event_id)
        assert event is not None
        assert event.status == OutboxStatus.PENDING.value
        assert event.attempts == 1
        assert event.available_at == now + timedelta(seconds=5)
        assert event.last_error is not None
        assert "forced SMTP failure" in event.last_error

    early = dispatcher.process_batch(now=now + timedelta(seconds=1))
    assert early.claimed == 0
    assert len(port.sent) == 0

    second = dispatcher.process_batch(now=now + timedelta(seconds=5))
    assert second.failed == 1
    assert second.dead_lettered == 1
    with database.read_session() as session:
        event = session.get(OutboxEvent, event_id)
        assert event is not None
        assert event.status == OutboxStatus.DEAD_LETTER.value
        assert event.attempts == 2
        assert event.last_error is not None
        assert "forced SMTP failure" in event.last_error
        deliveries = session.scalars(select(EmailDelivery).order_by(EmailDelivery.attempt)).all()
        assert len(deliveries) == 2
        assert [delivery.status for delivery in deliveries] == [
            DeliveryStatus.FAILED.value,
            DeliveryStatus.FAILED.value,
        ]

    view = clerk_client.get(
        "/api/v1/admin/outbox/events",
        params={"status": "DEAD_LETTER"},
    )
    assert view.status_code == 200, view.text
    assert view.headers["cache-control"] == "no-store"
    body = view.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == event_id
    assert body["items"][0]["last_error"] is not None
    assert "forced SMTP failure" in body["items"][0]["last_error"]
    assert body["items"][0]["attempts"] == 2

    retried = clerk_client.post(
        f"/api/v1/admin/outbox/events/{event_id}/retry",
        headers=csrf(clerk_client),
    )
    assert retried.status_code == 200, retried.text
    assert retried.json()["event"]["status"] == "PENDING"
    assert retried.json()["event"]["attempts"] == 2
    assert retried.json()["event"]["max_attempts"] == 8

    with database.read_session() as session:
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "outbox.event.retried",
                AuditEvent.entity_id == event_id,
            )
        )
        assert audit is not None

    port.failures_remaining = 0
    completed = dispatcher.process_batch(now=now + timedelta(seconds=6))
    assert completed.sent == 1
    with database.read_session() as session:
        event = session.get(OutboxEvent, event_id)
        assert event is not None
        assert event.status == OutboxStatus.COMPLETED.value
        assert event.last_error is None
        deliveries = session.scalars(select(EmailDelivery).order_by(EmailDelivery.attempt)).all()
        assert [delivery.status for delivery in deliveries] == [
            DeliveryStatus.FAILED.value,
            DeliveryStatus.FAILED.value,
            DeliveryStatus.SENT.value,
        ]
    assert len(port.sent) == 1


def test_worker_loop_dispatches_test_email_and_permissions(
    app: FastAPI,
    database: Database,
    app_settings: Settings,
    clerk_client: TestClient,
    plain_client: TestClient,
    tmp_path: Path,
) -> None:
    forbidden = plain_client.get("/api/v1/admin/outbox/events")
    assert forbidden.status_code == 403

    missing_csrf = clerk_client.post(
        "/api/v1/admin/outbox/test-email",
        json={"recipient": RECIPIENT, "locale": "en"},
    )
    assert missing_csrf.status_code == 403
    assert missing_csrf.json()["code"] == "CSRF_INVALID"

    response = clerk_client.post(
        "/api/v1/admin/outbox/test-email",
        json={"recipient": RECIPIENT, "locale": "en"},
        headers=csrf(clerk_client),
    )
    assert response.status_code == 202, response.text
    queued = response.json()
    assert queued["deduplicated"] is False
    assert queued["event"]["status"] == "PENDING"
    assert queued["event"]["recipient"] == RECIPIENT
    event_id = queued["event"]["id"]

    with database.read_session() as session:
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "outbox.email.enqueued",
                AuditEvent.entity_id == event_id,
            )
        )
        assert audit is not None

    port = MemoryEmailPort()
    worker = Worker(
        database,
        heartbeat_path=tmp_path / "worker-heartbeat",
        email_port=port,
        app_settings=app_settings,
    )
    thread = Thread(target=worker.run, daemon=True)
    thread.start()
    try:
        assert wait_for_sent(port)
    finally:
        worker.request_stop()
        thread.join(timeout=3)
    assert not thread.is_alive()
    assert port.sent[0].subject == "OficinaTFE — test message"
    assert "This is a test message" in port.sent[0].text_body

    completed = clerk_client.get(
        "/api/v1/admin/outbox/events",
        params={"status": "COMPLETED"},
    )
    assert completed.status_code == 200
    assert completed.json()["total"] == 1
    assert completed.json()["items"][0]["id"] == event_id


class StatusCheckingPort(MemoryEmailPort):
    """Assert the worker has committed its claim before sending."""

    def __init__(self, database: Database) -> None:
        super().__init__()
        self.database = database
        self.observed_statuses: list[str] = []

    def send(self, message: EmailMessage) -> EmailSendResult:
        with self.database.read_session() as session:
            event = session.scalar(select(OutboxEvent))
            assert event is not None
            self.observed_statuses.append(event.status)
        return super().send(message)


def test_email_io_happens_outside_the_write_transaction(
    database: Database,
    outbox_settings: Settings,
) -> None:
    port = StatusCheckingPort(database)
    enqueue_test_event(database)
    dispatcher = OutboxDispatcher(database, port, outbox_settings, worker_id="worker-io")
    summary = dispatcher.process_batch(now=utc_now())

    assert summary.sent == 1
    assert port.observed_statuses == [OutboxStatus.CLAIMED.value]
    with database.read_session() as session:
        event = session.scalar(select(OutboxEvent))
        assert event is not None
        assert event.status == OutboxStatus.COMPLETED.value


def test_google_and_mailpit_transports_are_configuration_driven() -> None:
    with pytest.raises(ValidationError, match="only allowed in development"):
        Settings(
            environment="production",
            secret_key=SecretStr("production-secret-value-with-32-chars"),
            email_transport="mailpit",
        )

    with pytest.raises(ValidationError, match="TFEM_SMTP_USERNAME"):
        Settings(
            environment="test",
            email_transport="google",
            smtp_host="smtp.example.com",
            smtp_port=587,
            smtp_security="starttls",
        )

    mailpit_settings = Settings(
        environment="test",
        email_transport="mailpit",
        smtp_host="mailpit",
        smtp_port=1025,
        smtp_from="tfemngr@example.com",
    )
    mailpit = build_email_port(mailpit_settings)
    assert isinstance(mailpit, MailpitEmailPort)
    assert mailpit.provider_name == "mailpit"
    assert mailpit.username is None

    google_settings = Settings(
        environment="test",
        email_transport="google",
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_security="starttls",
        smtp_from="tfemngr@example.com",
        smtp_username="mailer@example.com",
        smtp_password=SecretStr("not-in-source"),
    )
    google = build_email_port(google_settings)
    assert isinstance(google, GoogleEducationEmailPort)
    assert google.provider_name == "google-education"
    assert google.username == "mailer@example.com"
    assert "not-in-source" not in repr(google_settings)


def test_test_template_is_versioned_and_bilingual() -> None:
    catalan = render_template(
        template_key=TEST_TEMPLATE_KEY,
        template_version=TEST_TEMPLATE_VERSION,
        locale=EmailLocale.CA,
        variables={"recipient": RECIPIENT},
    )
    english = render_template(
        template_key=TEST_TEMPLATE_KEY,
        template_version=TEST_TEMPLATE_VERSION,
        locale=EmailLocale.EN,
        variables={"recipient": RECIPIENT},
    )

    assert catalan.subject != english.subject
    assert "missatge de prova" in catalan.text_body
    assert "This is a test message" in english.text_body
    assert catalan.recipient == RECIPIENT
    assert english.recipient == RECIPIENT
    assert catalan.text_body != english.text_body


def test_defence_and_eligibility_templates_render_both_locales() -> None:
    cases = (
        (
            DEFENCE_APPOINTMENT_CONFIRMED_TEMPLATE,
            {
                "thesis_title": "Reliable systems",
                "call_name": "Ordinary call",
                "defence_date": "2026-12-02",
                "start_time": "09:00",
                "end_time": "10:00",
                "room_name": "Aula 1",
            },
        ),
        (
            DEFENCE_APPOINTMENT_RESCHEDULED_TEMPLATE,
            {
                "thesis_title": "Reliable systems",
                "call_name": "Ordinary call",
                "previous_defence_date": "2026-12-01",
                "previous_start_time": "09:00",
                "previous_end_time": "10:00",
                "previous_room_name": "Aula 1",
                "defence_date": "2026-12-02",
                "start_time": "10:00",
                "end_time": "11:00",
                "room_name": "Aula 2",
            },
        ),
        (
            DEFENCE_APPOINTMENT_CANCELLED_TEMPLATE,
            {
                "thesis_title": "Reliable systems",
                "call_name": "Ordinary call",
                "previous_defence_date": "2026-12-02",
                "previous_start_time": "09:00",
                "previous_end_time": "10:00",
                "previous_room_name": "Aula 1",
                "reason": "The committee could not attend.",
            },
        ),
        (
            DEFENCE_COMMITTEE_REPLACEMENT_TEMPLATE,
            {
                "thesis_title": "Reliable systems",
                "call_name": "Ordinary call",
                "defence_date": "2026-12-02",
                "start_time": "09:00",
                "end_time": "10:00",
                "room_name": "Aula 1",
                "changed_roles": "President",
                "reason": "The member cannot continue.",
            },
        ),
        (
            DEFENCE_COMMITTEE_REPLACEMENT_UNSCHEDULED_TEMPLATE,
            {
                "thesis_title": "Reliable systems",
                "call_name": "Ordinary call",
                "changed_roles": "President",
                "reason": "The member cannot continue.",
            },
        ),
        (
            COMMITTEE_ISSUE_DISMISSED_TEMPLATE,
            {
                "thesis_title": "Reliable systems",
                "reason": "The committee service is unchanged.",
            },
        ),
        (
            COMMITTEE_ISSUE_REPLACEMENT_FAILED_TEMPLATE,
            {
                "thesis_title": "Reliable systems",
            },
        ),
        (
            ELIGIBILITY_CONFIRMED_TEMPLATE,
            {
                "title": "Reliable systems",
                "term": "T1",
                "inscription_deadline": "2026-10-15 23:59",
                "enrolment_opens_at": "2026-09-01 08:00",
                "enrolment_closes_at": "2026-11-15 23:59",
            },
        ),
        (
            ELIGIBILITY_CORRECTION_TEMPLATE,
            {
                "title": "Reliable systems",
                "term": "T1",
                "reason": "The Registrar's Office corrected the record.",
            },
        ),
    )
    for template, variables in cases:
        for locale in (EmailLocale.CA, EmailLocale.EN):
            message = render_template(
                template_key=template.key,
                template_version=template.version,
                locale=locale,
                variables={**variables, "recipient": RECIPIENT},
            )
            assert message.subject
            assert message.text_body
            assert "{" not in message.subject
            assert "{" not in message.text_body


def test_topic_opening_templates_use_publication_wording() -> None:
    cases = (
        (TOPIC_OPENED_TEMPLATE, {"title": "A topic"}),
        (
            CO_ADVISOR_TOPIC_OPENED_TEMPLATE,
            {"title": "A topic", "advisor": "Jordi Serra", "degrees": "GINF"},
        ),
        (
            EXTERNAL_ADVISOR_TOPIC_OPENED_TEMPLATE,
            {"title": "A topic", "tutor": "Jordi Serra", "degrees": "GINF"},
        ),
    )
    for template, variables in cases:
        for locale in (EmailLocale.CA, EmailLocale.EN):
            message = render_template(
                template_key=template.key,
                template_version=template.version,
                locale=locale,
                variables={**variables, "recipient": RECIPIENT},
            )
            body = message.text_body.lower()
            subject = message.subject.lower()
            if locale is EmailLocale.CA:
                assert "publicat" in body
                assert "publicat" in subject
                assert "obert" not in body
                assert "obert" not in subject
                if template in (
                    CO_ADVISOR_TOPIC_OPENED_TEMPLATE,
                    EXTERNAL_ADVISOR_TOPIC_OPENED_TEMPLATE,
                ):
                    assert "ofertat a les titulacions" in body
                    assert "titulacions ofertes" not in body
            else:
                assert "published" in body
                assert "published" in subject
                assert "opened" not in body
                assert "opened" not in subject


def test_assignment_and_rejection_templates_explain_next_state() -> None:
    assigned_ca = render_template(
        template_key=TOPIC_REQUEST_ASSIGNED_OTHER_TEMPLATE.key,
        template_version=TOPIC_REQUEST_ASSIGNED_OTHER_TEMPLATE.version,
        locale=EmailLocale.CA,
        variables={"title": "A topic", "recipient": RECIPIENT},
    )
    assigned_en = render_template(
        template_key=TOPIC_REQUEST_ASSIGNED_OTHER_TEMPLATE.key,
        template_version=TOPIC_REQUEST_ASSIGNED_OTHER_TEMPLATE.version,
        locale=EmailLocale.EN,
        variables={"title": "A topic", "recipient": RECIPIENT},
    )
    assert "s'ha tancat" in assigned_ca.text_body
    assert "has been closed" in assigned_en.text_body
    assert "torna a estar disponible" not in assigned_ca.text_body
    assert "available again" not in assigned_en.text_body

    reopened_ca = render_template(
        template_key=TOPIC_REQUEST_REOPENED_TEMPLATE.key,
        template_version=TOPIC_REQUEST_REOPENED_TEMPLATE.version,
        locale=EmailLocale.CA,
        variables={"title": "A topic", "recipient": RECIPIENT},
    )
    reopened_en = render_template(
        template_key=TOPIC_REQUEST_REOPENED_TEMPLATE.key,
        template_version=TOPIC_REQUEST_REOPENED_TEMPLATE.version,
        locale=EmailLocale.EN,
        variables={"title": "A topic", "recipient": RECIPIENT},
    )
    assert "torna a estar disponible" in reopened_ca.text_body
    assert "available again" in reopened_en.text_body

    rejected_ca = render_template(
        template_key=THESIS_DRAFT_REJECTED_TEMPLATE.key,
        template_version=THESIS_DRAFT_REJECTED_TEMPLATE.version,
        locale=EmailLocale.CA,
        variables={"title": "A topic", "student": "Ada", "recipient": RECIPIENT},
    )
    rejected_en = render_template(
        template_key=THESIS_DRAFT_REJECTED_TEMPLATE.key,
        template_version=THESIS_DRAFT_REJECTED_TEMPLATE.version,
        locale=EmailLocale.EN,
        variables={"title": "A topic", "student": "Ada", "recipient": RECIPIENT},
    )
    assert "publicat de nou" in rejected_ca.text_body
    assert "published again" in rejected_en.text_body


def test_request_accepted_template_uses_recipient_voice() -> None:
    variables = {"title": "H04-7-01 Topic title", "recipient": RECIPIENT}
    catalan = render_template(
        template_key=TOPIC_REQUEST_ACCEPTED_TEMPLATE.key,
        template_version=TOPIC_REQUEST_ACCEPTED_TEMPLATE.version,
        locale=EmailLocale.CA,
        variables=variables,
    )
    english = render_template(
        template_key=TOPIC_REQUEST_ACCEPTED_TEMPLATE.key,
        template_version=TOPIC_REQUEST_ACCEPTED_TEMPLATE.version,
        locale=EmailLocale.EN,
        variables=variables,
    )

    assert "S'ha acceptat la vostra sol·licitud del tema" in catalan.text_body
    assert "La sol·licitud del tema" not in catalan.text_body
    assert "Your request for the topic" in english.text_body


def test_registrar_rejection_template_includes_reason_and_details() -> None:
    variables = {
        "title": "A topic",
        "reason": "the thesis data does not match",
        "notes": "The student record has a different degree.",
        "recipient": RECIPIENT,
    }
    for locale in (EmailLocale.CA, EmailLocale.EN):
        message = render_template(
            template_key=REGISTRAR_REJECTED_TEMPLATE.key,
            template_version=REGISTRAR_REJECTED_TEMPLATE.version,
            locale=locale,
            variables=variables,
        )
        assert "the thesis data does not match" in message.text_body
        assert "The student record has a different degree." in message.text_body
        assert "published" in message.text_body or "publicat" in message.text_body


def test_audit_table_rejects_updates_and_deletes(database: Database) -> None:
    with database.write_session() as session:
        record_audit(
            session,
            action="test.audit.append_only",
            entity_type="test",
            entity_id="test-1",
            after={"value": 1},
        )

    with pytest.raises(DatabaseError, match="append-only"), database.write_session() as session:
        session.execute(text("UPDATE audit_event SET action = 'tampered'"))

    with pytest.raises(DatabaseError, match="append-only"), database.write_session() as session:
        session.execute(text("DELETE FROM audit_event"))

    with database.read_session() as session:
        assert session.scalar(select(func.count()).select_from(AuditEvent)) == 1


def test_worker_logs_outbox_request_id(
    database: Database,
    outbox_settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    port = MemoryEmailPort()
    event_id, _ = enqueue_test_event(
        database,
        request_id="api-request-correlation-1",
    )
    dispatcher = OutboxDispatcher(database, port, outbox_settings, worker_id="worker-logs")
    dispatcher_logger = logging.getLogger("backend.modules.notifications.dispatcher")
    previous_level = dispatcher_logger.level
    previous_disabled = dispatcher_logger.disabled
    dispatcher_logger.setLevel(logging.INFO)
    dispatcher_logger.disabled = False

    try:
        with caplog.at_level(
            "INFO",
            logger="backend.modules.notifications.dispatcher",
        ):
            summary = dispatcher.process_batch(now=utc_now())
    finally:
        dispatcher_logger.setLevel(previous_level)
        dispatcher_logger.disabled = previous_disabled

    assert summary.sent == 1
    with database.read_session() as session:
        event = session.get(OutboxEvent, event_id)
        assert event is not None
        assert event.request_id == "api-request-correlation-1"
    completed = [
        record for record in caplog.records if getattr(record, "event_id", None) == event_id
    ]
    assert completed
    assert completed[-1].request_id == "api-request-correlation-1"


def test_permission_matrix_includes_outbox_management() -> None:
    assert Permission.OUTBOX_READ in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.OUTBOX_MANAGE in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.OUTBOX_READ not in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.OUTBOX_MANAGE not in permissions_for_roles({Role.TEACHER})


def test_dead_letter_view_requires_an_authorized_actor(plain_client: TestClient) -> None:
    response = plain_client.get("/api/v1/admin/outbox/events")
    assert response.status_code == 403
    detail = cast(dict[str, object], response.json())
    assert detail["code"] == "NOT_AUTHORIZED"
