"""P2.8 cross-package invariants for attempts, committees, and appointments."""

from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from backend.modules.audit.models import AuditEvent
from backend.modules.committees.models import Committee, CommitteeMember, CommitteeRun
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.notifications.models import OutboxEvent
from backend.modules.reference.models import DefenceCall, DefenceSlot
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.scheduling.worker import SchedulingWorker
from backend.platform.db import Database
from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeStatus,
    DefenceAppointmentState,
    RecordStatus,
    SchedulingRunStatus,
    ThesisAttemptStatus,
)
from backend.shared.time import utc_now
from tests.test_scheduling import (
    SchedulingFixture,
    _appointment_version,
    _create_appointment,
    _create_run,
    bare_committee_fixture,  # noqa: F401 - imported fixture
    scheduling_fixture,  # noqa: F401 - imported fixture
)


def _active_appointments(database: Database, attempt_id: str) -> list[DefenceAppointment]:
    with database.read_session() as session:
        return list(
            session.scalars(
                select(DefenceAppointment).where(
                    DefenceAppointment.attempt_id == attempt_id,
                    DefenceAppointment.state.in_(
                        (
                            DefenceAppointmentState.PROVISIONAL.value,
                            DefenceAppointmentState.CONFIRMED.value,
                        )
                    ),
                )
            ).all()
        )


def test_completed_run_and_confirmed_appointment_keep_scope_and_evidence(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,  # noqa: F811 - imported fixture
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del app
    admin, headers, _ = superuser_client
    fixture = scheduling_fixture
    run_body = _create_run(admin, headers, fixture.committee.current_call_id)

    worker = SchedulingWorker(database, worker_id="invariant-worker")
    result = worker.process_next()
    assert result is not None, "the worker did not execute the run"
    assert result.status == SchedulingRunStatus.COMPLETED.value, result

    with database.read_session() as session:
        run = session.get(SchedulingRun, run_body["id"])
        attempt = session.get(ThesisAttempt, fixture.committee.attempt_id)
        committee = session.get(Committee, fixture.committee.committee_id)
        appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == fixture.committee.attempt_id
            )
        )
        assert run is not None and attempt is not None and committee is not None
        assert appointment is not None
        slot = session.get(DefenceSlot, appointment.slot_id)

        assert run.call_id == attempt.call_id == committee.call_id
        assert run.term_id == attempt.term_id == committee.term_id
        assert run.target_count == run.assigned_count == 1
        assert run.status == SchedulingRunStatus.COMPLETED.value
        assert run.diagnostic_count == 0
        assert attempt.status == ThesisAttemptStatus.ENROLLED.value
        assert attempt.registrar_event_id
        assert committee.status == CommitteeStatus.ACTIVE.value
        assert committee.attempt_id == attempt.id

        members = list(
            session.scalars(
                select(CommitteeMember).where(CommitteeMember.committee_id == committee.id)
            ).all()
        )
        assert len(members) == 3
        assert {member.role for member in members} == {role.value for role in CommitteeMemberRole}
        assert len({member.teacher_id for member in members}) == 3
        assert all(member.full_time_snapshot for member in members)

        assert appointment.attempt_id == attempt.id
        assert appointment.committee_id == committee.id
        assert appointment.call_id == attempt.call_id
        assert appointment.run_id == run.id
        assert appointment.state == DefenceAppointmentState.PROVISIONAL.value
        assert appointment.pinned is False
        assert appointment.confirmed_at is None
        assert slot is not None and slot.call_id == appointment.call_id

    confirmed = admin.post(
        f"/api/v1/defence-appointments/{appointment.id}/confirm",
        headers=headers,
        json={"version": appointment.version},
    )
    assert confirmed.status_code == 200, confirmed.text
    body = confirmed.json()
    assert body["state"] == DefenceAppointmentState.CONFIRMED.value
    assert body["pinned"] is True
    assert body["confirmed_at"] is not None

    with database.read_session() as session:
        stored = session.get(DefenceAppointment, appointment.id)
        assert stored is not None
        assert stored.state == DefenceAppointmentState.CONFIRMED.value
        assert stored.pinned is True
        assert stored.confirmed_at is not None
        assert stored.confirmed_by_user_id is not None
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert "defence.appointment.confirmed" in actions
        outbox = session.scalar(
            select(OutboxEvent).where(
                OutboxEvent.aggregate_type == "defence_appointment",
                OutboxEvent.aggregate_id == appointment.id,
            )
        )
        assert outbox is not None
        assert "defence-appointment-confirmed" in outbox.payload_json

    assert len(_active_appointments(database, fixture.committee.attempt_id)) == 1


def test_reschedule_preserves_one_active_appointment_and_history(
    database: Database,
    scheduling_fixture: SchedulingFixture,  # noqa: F811 - imported fixture
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    fixture = scheduling_fixture
    appointment_id = _create_appointment(
        database,
        fixture,
        state=DefenceAppointmentState.CONFIRMED,
    )
    version = _appointment_version(database, appointment_id)

    response = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/reschedule",
        headers=headers,
        json={
            "version": version,
            "slot_id": fixture.slot_ids[1],
            "reason": "P2.8 invariant check.",
        },
    )
    assert response.status_code == 200, response.text
    successor = response.json()
    assert successor["id"] != appointment_id
    assert successor["state"] == DefenceAppointmentState.CONFIRMED.value
    assert successor["pinned"] is True
    assert successor["confirmed_at"] is not None
    assert successor["slot_id"] == fixture.slot_ids[1]

    with database.read_session() as session:
        old = session.get(DefenceAppointment, appointment_id)
        assert old is not None
        assert old.state == DefenceAppointmentState.SUPERSEDED.value
        assert old.superseded_by_id == successor["id"]
        assert old.confirmed_at is not None
        assert old.cancelled_at is None
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert "defence.appointment.rescheduled" in actions
        assert "defence.appointment.superseded" in actions
        outbox = session.scalar(
            select(OutboxEvent).where(
                OutboxEvent.aggregate_type == "defence_appointment",
                OutboxEvent.aggregate_id == successor["id"],
            )
        )
        assert outbox is not None
        assert "defence-appointment-rescheduled" in outbox.payload_json

    active = _active_appointments(database, fixture.committee.attempt_id)
    assert len(active) == 1
    assert active[0].id == successor["id"]


def test_attempt_and_active_committee_uniqueness(
    database: Database,
    scheduling_fixture: SchedulingFixture,  # noqa: F811 - imported fixture
) -> None:
    fixture = scheduling_fixture
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, fixture.committee.attempt_id)
        assert attempt is not None
        thesis_id = attempt.thesis_id
        student_id = attempt.student_id
        term_id = attempt.term_id
        call_id = attempt.call_id
        event_id = attempt.registrar_event_id

    with database.write_session() as session:
        session.add(
            DefenceCall(
                term_id=term_id,
                code="INV-ADD",
                name="Invariant additional call",
                kind="ADDITIONAL",
                submission_deadline=utc_now() + timedelta(days=30),
                enrolment_opens_at=utc_now(),
                enrolment_closes_at=utc_now() + timedelta(days=15),
                defence_starts_on=utc_now().date() + timedelta(days=60),
                defence_ends_on=utc_now().date() + timedelta(days=75),
                status=RecordStatus.ACTIVE.value,
            )
        )

    with database.read_session() as session:
        additional_call = session.scalar(select(DefenceCall).where(DefenceCall.code == "INV-ADD"))
        assert additional_call is not None
        additional_call_id = additional_call.id

    # The same thesis, term, and call is unique.
    with pytest.raises(IntegrityError), database.write_session() as session:
        session.add(
            ThesisAttempt(
                thesis_id=thesis_id,
                student_id=student_id,
                term_id=term_id,
                call_id=call_id,
                status=ThesisAttemptStatus.ENROLLED.value,
                enrolment_source=attempt.enrolment_source,
                enrolment_confirmed_at=utc_now(),
                registrar_event_id=event_id,
            )
        )

    # One active attempt per thesis and term also blocks the additional call.
    with pytest.raises(IntegrityError), database.write_session() as session:
        session.add(
            ThesisAttempt(
                thesis_id=thesis_id,
                student_id=student_id,
                term_id=term_id,
                call_id=additional_call_id,
                status=ThesisAttemptStatus.ENROLLED.value,
                enrolment_source="ADDITIONAL",
                enrolment_confirmed_at=utc_now(),
                registrar_event_id=event_id,
            )
        )

    with database.write_session() as session:
        stored = session.get(ThesisAttempt, fixture.committee.attempt_id)
        assert stored is not None
        stored.status = ThesisAttemptStatus.CANCELLED.value
        stored.cancellation_reason = "P2.8 invariant check."

    with database.write_session() as session:
        session.add(
            ThesisAttempt(
                thesis_id=thesis_id,
                student_id=student_id,
                term_id=term_id,
                call_id=additional_call_id,
                status=ThesisAttemptStatus.ENROLLED.value,
                enrolment_source="ADDITIONAL",
                enrolment_confirmed_at=utc_now(),
                registrar_event_id=event_id,
            )
        )

    with database.read_session() as session:
        active_attempts = session.scalar(
            select(func.count())
            .select_from(ThesisAttempt)
            .where(
                ThesisAttempt.thesis_id == thesis_id,
                ThesisAttempt.term_id == term_id,
                ThesisAttempt.status.in_(
                    (
                        ThesisAttemptStatus.ENROLLED.value,
                        ThesisAttemptStatus.UNDER_REVIEW.value,
                        ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value,
                        ThesisAttemptStatus.DEFENDED.value,
                    )
                ),
            )
        )
        assert active_attempts == 1
        assert (
            session.scalar(
                select(ThesisAttempt).where(
                    ThesisAttempt.thesis_id == thesis_id,
                    ThesisAttempt.call_id == additional_call_id,
                )
            )
            is not None
        )

    with database.write_session() as session:
        new_run = CommitteeRun(
            call_id=additional_call_id,
            term_id=term_id,
            scope="CALL",
            trigger="MAIN",
            status="COMPLETED",
            policy_version="committee-policy-v1",
            parameters_json="{}",
            completed_at=utc_now(),
        )
        session.add(new_run)
        session.flush()
        new_run_id = new_run.id

    # One active committee per attempt is a database invariant.
    with pytest.raises(IntegrityError), database.write_session() as session:
        session.add(
            Committee(
                run_id=new_run_id,
                attempt_id=fixture.committee.attempt_id,
                term_id=term_id,
                call_id=call_id,
                status=CommitteeStatus.ACTIVE.value,
                policy_version="committee-policy-v1",
            )
        )
