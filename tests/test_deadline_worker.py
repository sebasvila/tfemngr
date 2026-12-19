"""Q-012 deadline worker, expiry reconciliation, and backfill CLI tests."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

import pytest
from sqlalchemy import func, select

from backend.cli import deadlines as deadlines_cli
from backend.config import Settings
from backend.modules.admin.models import FoundationSetting
from backend.modules.audit.models import AuditEvent
from backend.modules.committees.models import Committee, CommitteeRun
from backend.modules.enrolment.deadlines import (
    DEADLINE_CUTOVER_KEY,
    EnrollmentDeadlineWorker,
)
from backend.modules.enrolment.lifecycle import AttemptLifecycleNotifications
from backend.modules.enrolment.models import (
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.notifications.models import OutboxEvent
from backend.modules.reference.models import (
    DefenceCall,
    DefenceSlot,
    DefenceSlotPattern,
    Room,
)
from backend.modules.scheduling.models import DefenceAppointment
from backend.platform.db import Database
from backend.platform.mail import MemoryEmailPort
from backend.shared.domain import (
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    CommitteeStatus,
    DefenceAppointmentSource,
    DefenceAppointmentState,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.time import utc_now
from tests.p31_support import (
    PASSWORD,
    P31World,
    add_attempt,
    create_world,
)
from worker.main import Worker


def _set_cutover(database: Database, value: datetime | None) -> None:
    with database.write_session() as session:
        setting = session.scalar(
            select(FoundationSetting).where(FoundationSetting.key == DEADLINE_CUTOVER_KEY)
        )
        if value is None:
            if setting is not None:
                session.delete(setting)
            return
        if setting is None:
            setting = FoundationSetting(
                key=DEADLINE_CUTOVER_KEY,
                value=value.isoformat(),
                description="Test cutover.",
            )
            session.add(setting)
        else:
            setting.value = value.isoformat()


def _set_call_deadline(
    database: Database,
    call_id: str,
    *,
    deadline: datetime,
    opens: datetime | None = None,
    closes: datetime | None = None,
    status: str | None = None,
) -> None:
    with database.write_session() as session:
        call = session.get(DefenceCall, call_id)
        assert call is not None
        call.submission_deadline = deadline
        if opens is not None:
            call.enrolment_opens_at = opens
        if closes is not None:
            call.enrolment_closes_at = closes
        if status is not None:
            call.status = status
        session.flush()


def _add_appointment_setup(
    database: Database,
    world: P31World,
    *,
    attempt_id: str,
    call_id: str,
    day: date | None = None,
) -> tuple[str, str, str]:
    with database.write_session() as session:
        room = Room(
            code=f"R-{attempt_id[-6:]}",
            name="Deadline test room",
            concurrent_defences=1,
            status="ACTIVE",
        )
        session.add(room)
        session.flush()
        pattern = DefenceSlotPattern(
            call_id=call_id,
            start_time=time(9),
            end_time=time(12),
            slot_size_minutes=60,
        )
        session.add(pattern)
        session.flush()
        slot = DefenceSlot(
            call_id=call_id,
            pattern_id=pattern.id,
            slot_date=day or (date.today() + timedelta(days=20)),
            start_time=time(9),
            end_time=time(10),
        )
        session.add(slot)
        session.flush()
        run = CommitteeRun(
            call_id=call_id,
            term_id=world.term1_id if call_id != world.term2_call_id else world.term2_id,
            scope=CommitteeRunScope.CALL.value,
            trigger=CommitteeRunTrigger.MAIN.value,
            status=CommitteeRunStatus.COMPLETED.value,
        )
        session.add(run)
        session.flush()
        committee = Committee(
            run_id=run.id,
            attempt_id=attempt_id,
            term_id=run.term_id,
            call_id=call_id,
            status=CommitteeStatus.ACTIVE.value,
        )
        session.add(committee)
        session.flush()
        appointment = DefenceAppointment(
            attempt_id=attempt_id,
            committee_id=committee.id,
            call_id=call_id,
            slot_id=slot.id,
            room_id=room.id,
            run_id=None,
            state=DefenceAppointmentState.PROVISIONAL.value,
            source=DefenceAppointmentSource.SCHEDULING_RUN.value,
            pinned=False,
        )
        session.add(appointment)
        session.flush()
        historical = DefenceAppointment(
            attempt_id=attempt_id,
            committee_id=committee.id,
            call_id=call_id,
            slot_id=slot.id,
            room_id=room.id,
            run_id=None,
            state=DefenceAppointmentState.CANCELLED.value,
            source=DefenceAppointmentSource.SCHEDULING_RUN.value,
            pinned=False,
            cancelled_at=utc_now() - timedelta(days=5),
            cancel_reason="Historical cancellation.",
        )
        session.add(historical)
        session.flush()
        return appointment.id, historical.id, committee.id


class RecordingNotifications(AttemptLifecycleNotifications):
    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str], datetime, datetime]] = []

    def on_attempt_expired(
        self,
        session,
        attempt,
        cancelled_appointment_ids,
        effective_at,
        now,
        request_id=None,
    ) -> None:
        del session, request_id
        self.calls.append((attempt.id, list(cancelled_appointment_ids), effective_at, now))


def test_worker_expires_due_ordinary_attempt_and_cancels_appointments(
    database: Database,
) -> None:
    world = create_world(database, prefix="W1")
    now = utc_now().replace(microsecond=0)
    cutover = now - timedelta(days=30)
    deadline = now - timedelta(days=2)
    _set_cutover(database, cutover)
    _set_call_deadline(database, world.ordinary_call_id, deadline=deadline)
    with database.write_session() as session:
        attempt, enrolment = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            external_reference="W1-ORD",
        )
        attempt_id = attempt.id
        enrolment_id = enrolment.id
        outcome_id = session.scalar(
            select(ThesisTermOutcome.id).where(
                ThesisTermOutcome.thesis_id == world.thesis_ids[0],
                ThesisTermOutcome.term_id == world.term1_id,
            )
        )
    appointment_id, historical_id, committee_id = _add_appointment_setup(
        database,
        world,
        attempt_id=attempt_id,
        call_id=world.ordinary_call_id,
    )
    notifications = RecordingNotifications()
    worker = EnrollmentDeadlineWorker(
        database,
        batch_size=10,
        clock=lambda: now,
        notifications=notifications,
    )
    summary = worker.process_once()
    assert summary.cutover is not None
    assert summary.processed_attempts == 1
    assert summary.processed_enrolments == 0
    assert summary.cancelled_appointments == 1
    assert summary.expired_attempt_ids == [attempt_id]
    assert summary.cancelled_appointment_ids == [appointment_id]

    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.EXPIRED.value
        assert attempt.expired_at is not None
        assert attempt.expired_at.replace(microsecond=0) == deadline.replace(microsecond=0)
        assert attempt.expiry_reason == "SUBMISSION_DEADLINE_PASSED"
        assert attempt.additional_call_eligible_at is not None
        assert attempt.additional_call_eligible_at.replace(microsecond=0) == deadline.replace(
            microsecond=0
        )
        enrolment = session.get(TermEnrolment, enrolment_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.ACTIVE.value
        outcome = session.get(ThesisTermOutcome, outcome_id)
        assert outcome is not None
        assert outcome.status == ThesisTermOutcomeStatus.PENDING.value
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == DefenceAppointmentState.CANCELLED.value
        assert appointment.cancelled_by_user_id is None
        assert appointment.cancelled_at is not None
        assert appointment.cancelled_at.replace(microsecond=0) == now.replace(microsecond=0)
        assert appointment.cancel_reason == "SUBMISSION_DEADLINE_EXPIRED"
        historical = session.get(DefenceAppointment, historical_id)
        assert historical is not None
        assert historical.cancel_reason == "Historical cancellation."
        committee = session.get(Committee, committee_id)
        assert committee is not None
        assert committee.status == CommitteeStatus.ACTIVE.value
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "enrollment.attempt.expired",
                AuditEvent.entity_id == attempt_id,
            )
        )
        assert audit is not None
        assert audit.after_json is not None
        assert appointment_id in audit.after_json
        appointment_audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "defence.appointment.cancelled_on_expiry",
                AuditEvent.entity_id == appointment_id,
            )
        )
        assert appointment_audit is not None
        assert session.scalar(select(func.count()).select_from(OutboxEvent)) == 0
    assert len(notifications.calls) == 1
    assert notifications.calls[0][0] == attempt_id
    assert notifications.calls[0][1] == [appointment_id]

    repeated = worker.process_once(now=deadline + timedelta(days=5))
    assert repeated.processed_attempts == 0
    assert repeated.cancelled_appointments == 0
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        assert attempt.expired_at is not None
        assert attempt.expired_at.replace(microsecond=0) == deadline.replace(microsecond=0)
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(
                    AuditEvent.action == "enrollment.attempt.expired",
                    AuditEvent.entity_id == attempt_id,
                )
            )
            == 1
        )
    assert len(notifications.calls) == 1


def test_worker_requires_cutover_and_respects_batch_order(database: Database) -> None:
    world = create_world(database, prefix="W2", students=3)
    now = utc_now().replace(microsecond=0)
    cutover = now - timedelta(days=10)
    deadline = now - timedelta(days=1)
    _set_call_deadline(database, world.ordinary_call_id, deadline=deadline)
    with database.write_session() as session:
        attempt_ids = []
        for index in range(3):
            attempt, _ = add_attempt(
                session,
                world,
                thesis_id=world.thesis_ids[index],
                student_id=world.student_ids[index],
                term_id=world.term1_id,
                call_id=world.ordinary_call_id,
                external_reference=f"W2-ORD-{index}",
            )
            attempt_ids.append(attempt.id)
    _set_cutover(database, None)
    worker = EnrollmentDeadlineWorker(database, batch_size=2, clock=lambda: now)
    skipped = worker.process_once()
    assert skipped.cutover is None
    assert skipped.processed_attempts == 0
    with database.read_session() as session:
        assert {row.status for row in session.scalars(select(ThesisAttempt)).all()} == {
            ThesisAttemptStatus.ENROLLED.value
        }

    _set_cutover(database, cutover)
    first = worker.process_once()
    assert first.processed_attempts == 2
    assert set(first.expired_attempt_ids) == set(attempt_ids[:2])
    second = worker.process_once()
    assert second.processed_attempts == 1
    assert second.expired_attempt_ids == [attempt_ids[2]]
    third = worker.process_once()
    assert third.processed_attempts == 0


def test_worker_additional_expiry_no_new_flag_and_enrolment_only_expiry(
    database: Database,
) -> None:
    world = create_world(database, prefix="W3", students=2)
    now = utc_now().replace(microsecond=0)
    cutover = now - timedelta(days=10)
    _set_cutover(database, cutover)
    _set_call_deadline(
        database,
        world.ordinary_call_id,
        deadline=now - timedelta(days=2),
    )
    _set_call_deadline(
        database,
        world.additional_call_id,
        deadline=now - timedelta(days=1),
        opens=now - timedelta(days=10),
        closes=now - timedelta(days=3),
    )
    with database.write_session() as session:
        additional_attempt, additional_enrolment = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.additional_call_id,
            source=ThesisAttemptEnrolmentSource.ADDITIONAL,
            external_reference="W3-ADD",
        )
        additional_id = additional_attempt.id
        additional_enrolment_id = additional_enrolment.id
        no_attempt_enrolment = TermEnrolment(
            student_id=world.student_ids[1],
            thesis_id=world.thesis_ids[1],
            term_id=world.term1_id,
            status=TermEnrolmentStatus.ACTIVE.value,
        )
        session.add(no_attempt_enrolment)
        session.flush()
        no_attempt_enrolment_id = no_attempt_enrolment.id

    worker = EnrollmentDeadlineWorker(database, batch_size=10, clock=lambda: now)
    summary = worker.process_once()
    assert summary.processed_attempts == 1
    assert summary.processed_enrolments == 2
    assert set(summary.expired_attempt_ids) == {additional_id}
    assert set(summary.expired_enrolment_ids) == {
        additional_enrolment_id,
        no_attempt_enrolment_id,
    }
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, additional_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.EXPIRED.value
        assert attempt.additional_call_eligible_at is None
        for enrolment_id in (additional_enrolment_id, no_attempt_enrolment_id):
            enrolment = session.get(TermEnrolment, enrolment_id)
            assert enrolment is not None
            assert enrolment.status == TermEnrolmentStatus.EXPIRED.value
            assert enrolment.terminal_reason == "DEADLINE_EXHAUSTED"
        outcome = session.scalar(
            select(ThesisTermOutcome).where(
                ThesisTermOutcome.thesis_id == world.thesis_ids[1],
                ThesisTermOutcome.term_id == world.term1_id,
            )
        )
        assert outcome is not None
        assert outcome.status == ThesisTermOutcomeStatus.NO_DEFENCE.value
        assert outcome.reason == "NO_DEFENCE_AT_DEADLINE"
        assert outcome.actor_user_id is None


def test_worker_skips_cancelled_and_approved_attempts_without_rewriting_flags(
    database: Database,
) -> None:
    world = create_world(database, prefix="W4", students=2)
    now = utc_now().replace(microsecond=0)
    cutover = now - timedelta(days=10)
    _set_cutover(database, cutover)
    _set_call_deadline(
        database,
        world.ordinary_call_id,
        deadline=now - timedelta(days=1),
    )
    existing_flag = now - timedelta(days=15)
    with database.write_session() as session:
        cancelled_enrolment = TermEnrolment(
            student_id=world.student_ids[0],
            thesis_id=world.thesis_ids[0],
            term_id=world.term1_id,
            status=TermEnrolmentStatus.ACTIVE.value,
        )
        session.add(cancelled_enrolment)
        session.flush()
        cancelled, _ = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            status=ThesisAttemptStatus.CANCELLED,
            external_reference="W4-CANCEL",
            additional_call_eligible_at=existing_flag,
            enrolment=cancelled_enrolment,
        )
        cancelled_id = cancelled.id
        approved, _ = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[1],
            student_id=world.student_ids[1],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            status=ThesisAttemptStatus.APPROVED_FOR_DEFENCE,
            external_reference="W4-APPROVED",
        )
        approved_id = approved.id
    worker = EnrollmentDeadlineWorker(database, batch_size=10, clock=lambda: now)
    summary = worker.process_once()
    assert summary.processed_attempts == 0
    with database.read_session() as session:
        cancelled = session.get(ThesisAttempt, cancelled_id)
        assert cancelled is not None
        assert cancelled.status == ThesisAttemptStatus.CANCELLED.value
        assert cancelled.additional_call_eligible_at is not None
        assert cancelled.additional_call_eligible_at.replace(
            microsecond=0
        ) == existing_flag.replace(microsecond=0)
        approved = session.get(ThesisAttempt, approved_id)
        assert approved is not None
        assert approved.status == ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
        assert approved.additional_call_eligible_at is None


def test_worker_process_once_integration(database: Database, tmp_path) -> None:
    world = create_world(database, prefix="W5")
    now = utc_now().replace(microsecond=0)
    _set_cutover(database, now - timedelta(days=10))
    _set_call_deadline(database, world.ordinary_call_id, deadline=now - timedelta(days=1))
    with database.write_session() as session:
        attempt, _ = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            external_reference="W5-ORD",
        )
        attempt_id = attempt.id
    settings = Settings(
        environment="test",
        log_level="WARNING",
        database_url=database.database_url,
        runtime_dir=str(tmp_path),
    )
    deadline_worker = EnrollmentDeadlineWorker(
        database,
        batch_size=settings.deadline_batch_size,
        clock=lambda: now,
    )
    worker = Worker(
        database,
        heartbeat_path=tmp_path / "heartbeat",
        email_port=MemoryEmailPort(),
        app_settings=settings,
        deadline_worker=deadline_worker,
    )
    worker.process_once()
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.EXPIRED.value


def test_backfill_cli_dry_run_apply_guards_and_audit(
    database: Database,
    database_url: str,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    world = create_world(database, prefix="W6", students=2)
    now = utc_now().replace(microsecond=0)
    cutover = now - timedelta(days=5)
    before = cutover
    deadline = now - timedelta(days=6)
    monkeypatch.setenv("TFEM_ENVIRONMENT", "test")
    _set_cutover(database, cutover)
    _set_call_deadline(database, world.ordinary_call_id, deadline=deadline)
    _set_call_deadline(
        database,
        world.additional_call_id,
        deadline=now - timedelta(days=6),
        opens=now - timedelta(days=12),
        closes=now - timedelta(days=7),
    )
    _set_call_deadline(
        database,
        world.term2_call_id,
        deadline=cutover,
        opens=cutover - timedelta(days=20),
        closes=cutover - timedelta(days=5),
    )
    with database.write_session() as session:
        attempt, enrolment = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            external_reference="W6-ORD",
        )
        attempt_id = attempt.id
        enrolment_id = enrolment.id
        boundary_attempt, boundary_enrolment = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[1],
            student_id=world.student_ids[1],
            term_id=world.term2_id,
            call_id=world.term2_call_id,
            external_reference="W6-BOUNDARY",
        )
        boundary_id = boundary_attempt.id
        boundary_enrolment_id = boundary_enrolment.id
    appointment_id, _historical_id, _committee_id = _add_appointment_setup(
        database,
        world,
        attempt_id=attempt_id,
        call_id=world.ordinary_call_id,
    )

    rc = deadlines_cli.main(
        [
            "--database-url",
            database_url,
            "backfill",
            "--before",
            before.isoformat(),
            "--limit",
            "10",
        ]
    )
    assert rc == 0
    captured = capsys.readouterr()
    dry = __import__("json").loads(captured.out.strip())
    assert dry["mode"] == "dry-run"
    assert [item["attempt_id"] for item in dry["attempts"]] == [attempt_id]
    planned = dry["attempts"][0]
    assert planned["prior_status"] == "ENROLLED"
    assert planned["planned_status"] == "EXPIRED"
    assert planned["expiry_reason"] == "SUBMISSION_DEADLINE_PASSED"
    assert planned["cancelled_appointment_ids"] == [appointment_id]
    assert planned["planned_enrollment"]["planned_status"] == "EXPIRED"
    assert planned["planned_enrollment"]["planned_outcome_status"] == "NO_DEFENCE"
    assert [item["attempt_id"] for item in dry["attempts"]] == [attempt_id]
    assert dry["enrolments"] == []
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.ENROLLED.value
        apparatus = session.get(DefenceAppointment, appointment_id)
        assert apparatus is not None
        assert apparatus.state == DefenceAppointmentState.PROVISIONAL.value
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(AuditEvent.action == "enrollment.deadline.backfill_applied")
            )
            == 0
        )

    with pytest.raises(SystemExit):
        deadlines_cli.main(
            [
                "--database-url",
                database_url,
                "backfill",
                "--before",
                before.isoformat(),
                "--apply",
            ]
        )
    capsys.readouterr()
    with pytest.raises(SystemExit):
        deadlines_cli.main(
            [
                "--database-url",
                database_url,
                "backfill",
                "--before",
                before.isoformat().replace("+00:00", "+02:00"),
            ]
        )
    capsys.readouterr()
    future_rc = deadlines_cli.main(
        [
            "--database-url",
            database_url,
            "backfill",
            "--before",
            (cutover + timedelta(days=1)).isoformat(),
        ]
    )
    assert future_rc == 2
    capsys.readouterr()

    rc = deadlines_cli.main(
        [
            "--database-url",
            database_url,
            "backfill",
            "--before",
            before.isoformat(),
            "--apply",
            "--confirm-apply",
            "--limit",
            "10",
            "--operator",
            "ops-test",
            "--call-code",
            "W6-ORD",
        ]
    )
    assert rc == 0
    captured = capsys.readouterr()
    applied = __import__("json").loads(captured.out.strip())
    assert applied["mode"] == "apply"
    assert applied["counts"]["attempts"] == 1
    assert applied["counts"]["appointments"] == 1
    assert applied["applied"]["attempt_ids"] == [attempt_id]
    assert applied["applied"]["cancelled_appointment_ids"] == [appointment_id]
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.EXPIRED.value
        assert attempt.expired_at is not None
        assert attempt.expired_at.replace(microsecond=0) == deadline.replace(microsecond=0)
        assert attempt.additional_call_eligible_at is not None
        assert attempt.additional_call_eligible_at.replace(microsecond=0) == deadline.replace(
            microsecond=0
        )
        enrolment = session.get(TermEnrolment, enrolment_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.EXPIRED.value
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == DefenceAppointmentState.CANCELLED.value
        assert appointment.cancel_reason == "SUBMISSION_DEADLINE_EXPIRED"
        boundary = session.get(ThesisAttempt, boundary_id)
        assert boundary is not None
        assert boundary.status == ThesisAttemptStatus.ENROLLED.value
        boundary_enrolment = session.get(TermEnrolment, boundary_enrolment_id)
        assert boundary_enrolment is not None
        assert boundary_enrolment.status == TermEnrolmentStatus.ACTIVE.value
        assert session.scalar(select(func.count()).select_from(OutboxEvent)) == 0
        audit = session.scalar(
            select(AuditEvent).where(AuditEvent.action == "enrollment.deadline.backfill_applied")
        )
        assert audit is not None
        assert audit.after_json is not None
        assert "ops-test" in audit.after_json
        assert f'"environment": "{deadlines_cli.settings.environment}"' in audit.after_json
        assert attempt_id in audit.after_json
        assert appointment_id in audit.after_json
    assert boundary_id

    repeat_rc = deadlines_cli.main(
        [
            "--database-url",
            database_url,
            "backfill",
            "--before",
            before.isoformat(),
            "--apply",
            "--confirm-apply",
            "--limit",
            "10",
            "--operator",
            "ops-test",
        ]
    )
    assert repeat_rc == 0
    repeat = __import__("json").loads(capsys.readouterr().out.strip())
    assert repeat["counts"]["attempts"] == 0
    with database.read_session() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(AuditEvent.action == "enrollment.attempt.expired")
            )
            == 1
        )
    assert PASSWORD
