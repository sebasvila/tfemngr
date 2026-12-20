"""P3.4 student and approver reminder policy, worker, and integration tests."""

from __future__ import annotations

import json
import logging
from datetime import timedelta

import pytest
from fastapi import FastAPI
from pydantic import SecretStr, ValidationError
from sqlalchemy import select

from backend.config import Settings
from backend.modules.dossier.hooks import AttemptLifecycleNotifications
from backend.modules.enrolment.deadlines import DeadlineRunSummary
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.notifications.models import OutboxEvent
from backend.modules.notifications.reminders import (
    ReminderPolicy,
    ReminderRunSummary,
    ReminderWorker,
    SubmissionReminderWorker,
    enqueue_due_reminders,
)
from backend.modules.submissions.models import SubmissionVersion
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.platform.db import Database
from backend.platform.mail import MemoryEmailPort
from backend.shared.domain import ThesisAttemptStatus
from backend.shared.time import utc_now
from tests.p32_support import PDF_BYTES_REPLACEMENT, logged_in_client, upload_version
from tests.p33_support import (
    create_review_world,
    set_deadline,
    upload_submission_version,
)
from worker.main import Worker


def reminder_events(database: Database, template_key: str) -> list[dict[str, object]]:
    with database.read_session() as session:
        rows = list(
            session.scalars(
                select(OutboxEvent).order_by(OutboxEvent.created_at, OutboxEvent.id)
            ).all()
        )
        return [
            json.loads(row.payload_json)
            for row in rows
            if json.loads(row.payload_json).get("template_key") == template_key
        ]


def dedupe_keys(database: Database) -> list[str]:
    with database.read_session() as session:
        return list(session.scalars(select(OutboxEvent.dedupe_key)).all())


def test_student_reminder_thresholds_tightest_late_worker_and_idempotency(
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P34R1")
    now = utc_now().replace(microsecond=0)
    deadline = now + timedelta(days=6)
    set_deadline(database, world.ordinary_call_id, deadline)
    worker = ReminderWorker(database, clock=lambda: now)
    summary = worker.process_once()
    assert summary.scanned_student == 1
    assert summary.student_enqueued == 1
    assert summary.scanned_approver == 0
    assert summary.approver_enqueued == 0
    first_key = f"submission-deadline-reminder:{world.attempt_id}:{deadline.isoformat()}:7d"
    assert dedupe_keys(database) == [first_key]
    events = reminder_events(database, "submission-deadline-reminder")
    assert len(events) == 1
    assert events[0]["recipient"] == world.student_email
    assert events[0]["template_version"] == 1
    assert events[0]["variables"]["submission_deadline"]
    with database.read_session() as session:
        thesis = session.get(Thesis, world.thesis_id)
        assert thesis is not None
        assert events[0]["variables"]["thesis_title"] == thesis.title

    assert worker.process_once().student_enqueued == 0
    assert len(reminder_events(database, "submission-deadline-reminder")) == 1

    later = now + timedelta(days=4, hours=12)
    second_summary = worker.process_once(now=later)
    assert second_summary.student_enqueued == 1
    second_key = f"submission-deadline-reminder:{world.attempt_id}:{deadline.isoformat()}:2d"
    assert set(dedupe_keys(database)) == {first_key, second_key}
    assert len(reminder_events(database, "submission-deadline-reminder")) == 2

    # Strictly after deadline: no reminder.
    assert worker.process_once(now=deadline).student_enqueued == 0
    assert worker.process_once(now=deadline + timedelta(seconds=1)).student_enqueued == 0

    # Late worker: only the tightest current lead is enqueued.
    late_world = create_review_world(database, prefix="P34R2")
    late_deadline = now + timedelta(days=1)
    set_deadline(database, late_world.ordinary_call_id, late_deadline)
    late_summary = worker.process_once(now=now)
    assert late_summary.student_enqueued == 1
    late_key = (
        f"submission-deadline-reminder:{late_world.attempt_id}:{late_deadline.isoformat()}:2d"
    )
    assert late_key in dedupe_keys(database)
    assert (
        f"submission-deadline-reminder:{late_world.attempt_id}:{late_deadline.isoformat()}:7d"
        not in dedupe_keys(database)
    )

    # Approved/expired/cancelled/closed/defended attempts receive no reminder.
    excluded_world = create_review_world(database, prefix="P34R3")
    set_deadline(database, excluded_world.ordinary_call_id, now + timedelta(days=1))
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, excluded_world.attempt_id)
        assert attempt is not None
        for status in (
            ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value,
            ThesisAttemptStatus.EXPIRED.value,
            ThesisAttemptStatus.CANCELLED.value,
            ThesisAttemptStatus.CLOSED.value,
            ThesisAttemptStatus.DEFENDED.value,
        ):
            attempt.status = status
            session.flush()
            result = worker.process_once(now=now)
            assert f"submission-deadline-reminder:{excluded_world.attempt_id}:" not in " ".join(
                dedupe_keys(database)
            )
            del result
        attempt.status = ThesisAttemptStatus.CANCELLED.value
        session.flush()


def test_approver_reminder_thresholds_new_version_and_exclusions(
    app: FastAPI,
    database: Database,
) -> None:
    now = utc_now().replace(microsecond=0)
    world = create_review_world(database, prefix="P34R4")
    version = upload_submission_version(app, world)
    version_id = version["id"]
    deadline = now + timedelta(days=10)
    set_deadline(database, world.ordinary_call_id, deadline)
    worker = ReminderWorker(database)
    # Neither wait (5d) nor deadline lead (2d) is due yet.
    initial = worker.process_once(now=now)
    assert initial.scanned_approver == 0
    assert reminder_events(database, "submission-review-reminder") == []

    with database.write_session() as session:
        row = session.get(SubmissionVersion, version_id)
        assert row is not None
        row.created_at = now - timedelta(days=5, seconds=1)
        session.flush()
    due = worker.process_once(now=now)
    assert due.scanned_approver == 1
    assert due.approver_enqueued == 1
    key = f"submission-review-reminder:{version_id}:{deadline.isoformat()}"
    assert key in dedupe_keys(database)
    events = reminder_events(database, "submission-review-reminder")
    assert len(events) == 1
    assert events[0]["recipient"] == world.teacher_email
    assert events[0]["variables"]["submission_deadline"]
    assert worker.process_once(now=now).approver_enqueued == 0
    assert len(reminder_events(database, "submission-review-reminder")) == 1

    # Deadline lead threshold triggers independently from the wait threshold.
    lead_world = create_review_world(database, prefix="P34R5")
    lead_version = upload_submission_version(app, lead_world)
    lead_deadline = now + timedelta(days=1)
    set_deadline(database, lead_world.ordinary_call_id, lead_deadline)
    lead_summary = worker.process_once(now=now)
    assert lead_summary.approver_enqueued == 1
    lead_key = f"submission-review-reminder:{lead_version['id']}:{lead_deadline.isoformat()}"
    assert lead_key in dedupe_keys(database)
    assert worker.process_once(now=now).approver_enqueued == 0

    # A replacement active version gets a new key; superseded versions never remind.
    reset_world = create_review_world(database, prefix="P34R6")
    reset_version = upload_submission_version(app, reset_world)
    reset_deadline = now + timedelta(days=1)
    set_deadline(database, reset_world.ordinary_call_id, reset_deadline)
    assert worker.process_once(now=now).approver_enqueued == 1
    with logged_in_client(app, reset_world.student_email, reset_world.student_password) as student:
        replacement = upload_version(
            student,
            reset_world.attempt_id,
            expected_active_version_id=reset_version["id"],
            idempotency_key="p34-reminder-replacement",
            manuscript=("manuscript.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
        )
        assert replacement.status_code == 201, replacement.text
        replacement_id = replacement.json()["version"]["id"]
    assert worker.process_once(now=now).approver_enqueued == 1
    replacement_key = f"submission-review-reminder:{replacement_id}:{reset_deadline.isoformat()}"
    assert replacement_key in dedupe_keys(database)
    with database.write_session() as session:
        old = session.get(SubmissionVersion, reset_version["id"])
        assert old is not None and old.status == "SUPERSEDED"

    # At-or-after deadline, approved/expired/cancelled/closed/defended attempts exclude.
    excluded_world = create_review_world(database, prefix="P34R7")
    excluded_version = upload_submission_version(app, excluded_world)
    excluded_deadline = now + timedelta(days=1)
    set_deadline(database, excluded_world.ordinary_call_id, excluded_deadline)
    assert worker.process_once(now=excluded_deadline).approver_enqueued == 0
    assert worker.process_once(now=excluded_deadline + timedelta(seconds=1)).approver_enqueued == 0
    with database.write_session() as session:
        row = session.get(SubmissionVersion, excluded_version["id"])
        assert row is not None
        row.created_at = now - timedelta(days=6)
        attempt = session.get(ThesisAttempt, excluded_world.attempt_id)
        assert attempt is not None
        for status in (
            ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value,
            ThesisAttemptStatus.EXPIRED.value,
            ThesisAttemptStatus.CANCELLED.value,
            ThesisAttemptStatus.CLOSED.value,
            ThesisAttemptStatus.DEFENDED.value,
        ):
            attempt.status = status
            session.flush()
            assert worker.process_once(now=now).approver_enqueued == 0
            assert (
                f"submission-review-reminder:{excluded_version['id']}:"
                f"{excluded_deadline.isoformat()}" not in dedupe_keys(database)
            )
        attempt.status = ThesisAttemptStatus.CANCELLED.value
        session.flush()

    # Absent internal approver: nothing queued for that version.
    absent_world = create_review_world(database, prefix="P34R8")
    absent_version = upload_submission_version(app, absent_world)
    absent_deadline = now + timedelta(days=1)
    set_deadline(database, absent_world.ordinary_call_id, absent_deadline)
    with database.write_session() as session:
        supervisor = session.scalar(
            select(ThesisSupervisor).where(ThesisSupervisor.thesis_id == absent_world.thesis_id)
        )
        assert supervisor is not None
        session.delete(supervisor)
        session.flush()
    before_events = len(reminder_events(database, "submission-review-reminder"))
    worker.process_once(now=now)
    assert len(reminder_events(database, "submission-review-reminder")) == before_events
    assert (
        f"submission-review-reminder:{absent_version['id']}:{absent_deadline.isoformat()}"
        not in dedupe_keys(database)
    )


def test_reminder_batch_bound_aliases_and_settings_validation(database: Database) -> None:
    first_world = create_review_world(database, prefix="P34R9")
    second_world = create_review_world(database, prefix="P34RA")
    now = utc_now().replace(microsecond=0)
    first_deadline = now + timedelta(days=3)
    second_deadline = now + timedelta(days=4)
    set_deadline(database, first_world.ordinary_call_id, first_deadline)
    set_deadline(database, second_world.ordinary_call_id, second_deadline)
    summary = enqueue_due_reminders(
        database,
        policy=ReminderPolicy(batch_size=1),
        now=now,
    )
    assert summary.scanned_student == 1
    assert summary.student_enqueued == 1
    keys = dedupe_keys(database)
    assert keys == [
        f"submission-deadline-reminder:{first_world.attempt_id}:{first_deadline.isoformat()}:7d"
    ]
    assert (
        f"submission-deadline-reminder:{second_world.attempt_id}:{second_deadline.isoformat()}:7d"
        not in keys
    )
    assert SubmissionReminderWorker is ReminderWorker

    assert ReminderPolicy().student_first_lead_days == 7
    with pytest.raises(ValueError):
        ReminderPolicy(student_second_lead_days=7)
    with pytest.raises(ValueError):
        ReminderPolicy(batch_size=0)
    with pytest.raises(ValueError):
        ReminderPolicy(approver_wait_days=0)
    with pytest.raises(ValidationError):
        Settings(
            environment="test",
            secret_key=SecretStr("test-only-secret"),
            reminder_student_first_lead_days=2,
            reminder_student_second_lead_days=2,
        )
    with pytest.raises(ValidationError):
        Settings(
            environment="test",
            secret_key=SecretStr("test-only-secret"),
            reminder_batch_size=0,
        )
    with pytest.raises(ValidationError):
        Settings(
            environment="test",
            secret_key=SecretStr("test-only-secret"),
            reminder_approver_wait_days=0,
        )


def test_worker_wires_reminders_and_isolates_failures(
    database: Database,
    app_settings: Settings,
    tmp_path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    worker_logger = logging.getLogger("worker.main")
    previous_level = worker_logger.level
    previous_disabled = worker_logger.disabled
    worker_logger.setLevel(logging.INFO)
    worker_logger.disabled = False
    worker = Worker(
        database,
        heartbeat_path=tmp_path / "worker-heartbeat",
        email_port=MemoryEmailPort(),
        app_settings=app_settings,
        clock=lambda: 1000.0,
    )
    assert isinstance(worker._deadline_worker.notifications, AttemptLifecycleNotifications)

    calls: list[str] = []

    class Deadline:
        def process_once(self) -> DeadlineRunSummary:
            calls.append("deadline")
            return DeadlineRunSummary(cutover=None)

    class Reminder:
        def process_once(self) -> ReminderRunSummary:
            calls.append("reminder")
            return ReminderRunSummary(
                scanned_student=2,
                scanned_approver=1,
                student_enqueued=1,
                approver_enqueued=1,
            )

    worker._deadline_worker = Deadline()  # type: ignore[assignment]
    worker._reminders = Reminder()  # type: ignore[assignment]
    try:
        with caplog.at_level(logging.INFO, logger="worker.main"):
            worker.process_once()
            assert calls == ["deadline", "reminder"]
            assert any(
                record.getMessage() == "submission reminders evaluated" for record in caplog.records
            )

            class FailingReminder:
                def process_once(self) -> ReminderRunSummary:
                    calls.append("failing-reminder")
                    raise RuntimeError("reminder failure")

            worker._reminders = FailingReminder()  # type: ignore[assignment]
            worker.process_once()
            assert calls[-2:] == ["deadline", "failing-reminder"]
            assert any(
                record.getMessage() == "worker reminder task failed; continuing"
                for record in caplog.records
            )
    finally:
        worker_logger.setLevel(previous_level)
        worker_logger.disabled = previous_disabled
