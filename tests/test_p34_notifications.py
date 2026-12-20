# ruff: noqa: E501
"""P3.4 notification, expiry consolidation, and exceptional reconciliation tests."""

from __future__ import annotations

import json
from datetime import timedelta
from decimal import Decimal

from fastapi import FastAPI
from sqlalchemy import func, select

from backend.modules.admin.models import FoundationSetting
from backend.modules.audit.models import AuditEvent
from backend.modules.committees.models import Committee, CommitteeRun
from backend.modules.committees.planner import CommitteeTarget, PlannedMember
from backend.modules.committees.service import CommitteeService
from backend.modules.dossier.grants import sync_grants_for_committee
from backend.modules.dossier.hooks import (
    AttemptLifecycleNotifications,
    reconcile_exceptional_approval,
)
from backend.modules.dossier.models import SubmissionAccessGrant
from backend.modules.enrolment.deadlines import (
    DEADLINE_CUTOVER_KEY,
    EnrollmentDeadlineWorker,
)
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.notifications.contracts import EmailLocale
from backend.modules.notifications.models import OutboxEvent
from backend.modules.notifications.templates import (
    SUBMISSION_APPROVED_TEMPLATE,
    SUBMISSION_DEADLINE_EXPIRED_TEMPLATE,
    SUBMISSION_DEADLINE_REMINDER_TEMPLATE,
    SUBMISSION_DOSSIER_AVAILABLE_TEMPLATE,
    SUBMISSION_REVIEW_REMINDER_TEMPLATE,
    SUBMISSION_SUBMITTED_TEMPLATE,
    render_template,
)
from backend.modules.people.models import Person
from backend.modules.reference.models import DefenceCall, DefenceSlot
from backend.modules.reviews.models import ExceptionalApproval
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.submissions.models import SubmissionVersion
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.platform.db import Database
from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    DefenceAppointmentState,
    ThesisAttemptStatus,
)
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD
from tests.p32_support import (
    PDF_BYTES_REPLACEMENT,
    csrf,
    logged_in_client,
    upload_version,
)
from tests.p33_support import (
    create_review_world,
    make_vice,
    prepare_review_ready,
    set_deadline,
    upload_submission_version,
)
from tests.p34_support import (
    add_appointment,
    add_committee,
    approve_normally,
    make_committee_teachers,
    teacher_identity,
)

RECIPIENT = "recipient@example.com"


def outbox_events(database: Database) -> list[tuple[OutboxEvent, dict[str, object]]]:
    with database.read_session() as session:
        rows = list(
            session.scalars(
                select(OutboxEvent).order_by(OutboxEvent.created_at, OutboxEvent.id)
            ).all()
        )
        return [(row, json.loads(row.payload_json)) for row in rows]


def template_events(database: Database, template_key: str) -> list[dict[str, object]]:
    return [
        payload
        for _row, payload in outbox_events(database)
        if payload.get("template_key") == template_key
    ]


def person_id_for_email(database: Database, email: str) -> str:
    with database.read_session() as session:
        person_id = session.scalar(select(Person.id).where(Person.email == email))
        assert person_id is not None
        return person_id


def set_cutover(database: Database, value) -> None:
    with database.write_session() as session:
        setting = session.scalar(
            select(FoundationSetting).where(FoundationSetting.key == DEADLINE_CUTOVER_KEY)
        )
        if setting is None:
            setting = FoundationSetting(
                key=DEADLINE_CUTOVER_KEY,
                value=value.isoformat(),
                description="P3.4 test cutover.",
            )
            session.add(setting)
        else:
            setting.value = value.isoformat()
        session.flush()


def test_p34_template_catalogue_exact_copy() -> None:
    cases = [
        (
            SUBMISSION_SUBMITTED_TEMPLATE,
            "OficinaTFE — lliurament pendent de revisió: Systematic",
            "OficinaTFE — submission awaiting review: Systematic",
            "S'ha tramès la versió 2 del treball «Systematic» per a la convocatòria Call. La data límit de lliurament és 2026-12-31 23:59. Reviseu el lliurament a OficinaTFE.",
            "Version 2 of the thesis “Systematic” was submitted for the call Call. The submission deadline is 2026-12-31 23:59. Review the submission in OficinaTFE.",
            {
                "thesis_title": "Systematic",
                "call_name": "Call",
                "version_number": "2",
                "submission_deadline": "2026-12-31 23:59",
                "recipient": RECIPIENT,
            },
        ),
        (
            SUBMISSION_APPROVED_TEMPLATE,
            "OficinaTFE — treball autoritzat per a defensa: Systematic",
            "OficinaTFE — thesis approved for defence: Systematic",
            "El treball «Systematic» ha estat autoritzat per a defensa a la convocatòria Call. Data d'autorització: 2026-12-20 10:00.",
            "The thesis “Systematic” was approved for defence in the call Call. Approval time: 2026-12-20 10:00.",
            {
                "thesis_title": "Systematic",
                "call_name": "Call",
                "approved_at": "2026-12-20 10:00",
                "recipient": RECIPIENT,
            },
        ),
        (
            SUBMISSION_DOSSIER_AVAILABLE_TEMPLATE,
            "OficinaTFE — dossier de defensa disponible: Systematic",
            "OficinaTFE — defence dossier available: Systematic",
            "El dossier de defensa del treball «Systematic» ja és disponible per al tribunal a la convocatòria Call. Podeu consultar-lo i descarregar-ne els fitxers a OficinaTFE.",
            "The defence dossier for the thesis “Systematic” is now available to the committee for the call Call. View it and download its files in OficinaTFE.",
            {
                "thesis_title": "Systematic",
                "call_name": "Call",
                "recipient": RECIPIENT,
            },
        ),
        (
            SUBMISSION_DEADLINE_EXPIRED_TEMPLATE,
            "OficinaTFE — data límit de lliurament superada: Systematic",
            "OficinaTFE — submission deadline passed: Systematic",
            "La data límit de lliurament de la convocatòria Call per al treball «Systematic» ha passat sense autorització per a defensa, i l'intent ha vençut. Note. Consulteu les dates de la convocatòria a OficinaTFE.",
            "The submission deadline for the call Call for the thesis “Systematic” passed without approval for defence, and the attempt has expired. Note. Check the call dates in OficinaTFE.",
            {
                "thesis_title": "Systematic",
                "call_name": "Call",
                "submission_deadline": "2026-12-20 10:00",
                "appointment_note": "Note.",
                "recipient": RECIPIENT,
            },
        ),
        (
            SUBMISSION_DEADLINE_REMINDER_TEMPLATE,
            "OficinaTFE — recordatori de data límit de lliurament: Systematic",
            "OficinaTFE — submission deadline reminder: Systematic",
            "La data límit de lliurament de la convocatòria Call per al treball «Systematic» és 2026-12-31 23:59. Reviseu l'estat del vostre lliurament a OficinaTFE.",
            "The submission deadline for the call Call for the thesis “Systematic” is 2026-12-31 23:59. Check your submission status in OficinaTFE.",
            {
                "thesis_title": "Systematic",
                "call_name": "Call",
                "submission_deadline": "2026-12-31 23:59",
                "recipient": RECIPIENT,
            },
        ),
        (
            SUBMISSION_REVIEW_REMINDER_TEMPLATE,
            "OficinaTFE — revisió pendent: Systematic",
            "OficinaTFE — review pending: Systematic",
            "Hi ha una versió del treball «Systematic» pendent de revisió per a la convocatòria Call. La data límit de lliurament és 2026-12-31 23:59.",
            "A version of the thesis “Systematic” is awaiting review for the call Call. The submission deadline is 2026-12-31 23:59.",
            {
                "thesis_title": "Systematic",
                "call_name": "Call",
                "submission_deadline": "2026-12-31 23:59",
                "recipient": RECIPIENT,
            },
        ),
    ]
    for template, ca_subject, en_subject, ca_body, en_body, variables in cases:
        assert template.version == 1
        ca = render_template(
            template_key=template.key,
            template_version=1,
            locale=EmailLocale.CA,
            variables=variables,
        )
        en = render_template(
            template_key=template.key,
            template_version=1,
            locale=EmailLocale.EN,
            variables=variables,
        )
        assert ca.subject == ca_subject
        assert en.subject == en_subject
        assert ca.text_body == ca_body + "\n\nOficinaTFE"
        assert en.text_body == en_body + "\n\nOficinaTFE"


def test_upload_notification_once_per_version_and_actor_rules(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P34N1")
    with logged_in_client(app, world.student_email, world.student_password) as student:
        first = upload_version(student, world.attempt_id, idempotency_key="p34-upload-1")
        assert first.status_code == 201, first.text
        version1_id = first.json()["version"]["id"]
        replay = upload_version(student, world.attempt_id, idempotency_key="p34-upload-1")
        assert replay.status_code == 200, replay.text
        assert replay.json()["replayed"] is True
        second = upload_version(
            student,
            world.attempt_id,
            expected_active_version_id=version1_id,
            idempotency_key="p34-upload-2",
            manuscript=("manuscript.pdf", PDF_BYTES_REPLACEMENT, "application/pdf"),
        )
        assert second.status_code == 201, second.text
        version2_id = second.json()["version"]["id"]

    events = template_events(database, "submission-submitted")
    assert len(events) == 2
    teacher_person_id = person_id_for_email(database, world.teacher_email)
    with database.read_session() as session:
        thesis = session.get(Thesis, world.thesis_id)
        call = session.get(DefenceCall, world.ordinary_call_id)
        submission_version = session.get(SubmissionVersion, version2_id)
        assert thesis is not None and call is not None
        assert submission_version is not None
        keys = {
            row.dedupe_key
            for row in session.scalars(
                select(OutboxEvent).where(OutboxEvent.aggregate_type == "submission_version")
            ).all()
        }
        assert f"submission-submitted:{version1_id}:{teacher_person_id}" in keys
        assert f"submission-submitted:{version2_id}:{teacher_person_id}" in keys
        assert thesis.title and call.name
    assert events[0]["recipient"] == world.teacher_email
    assert events[0]["template_version"] == 1
    assert events[0]["variables"]["thesis_title"] == thesis.title
    assert events[0]["variables"]["call_name"] == call.name
    assert events[0]["variables"]["version_number"] == "1"
    assert events[0]["variables"]["submission_deadline"]
    assert events[1]["variables"]["version_number"] == "2"

    # Missing internal approver: no notification.
    no_approver_world = create_review_world(database, prefix="P34N2")
    with database.write_session() as session:
        supervisor = session.scalar(
            select(ThesisSupervisor).where(
                ThesisSupervisor.thesis_id == no_approver_world.thesis_id
            )
        )
        assert supervisor is not None
        session.delete(supervisor)
        session.flush()
    before = len(template_events(database, "submission-submitted"))
    with logged_in_client(
        app, no_approver_world.student_email, no_approver_world.student_password
    ) as student:
        response = upload_version(
            student,
            no_approver_world.attempt_id,
            idempotency_key="p34-upload-no-approver",
        )
        assert response.status_code == 201, response.text
    assert len(template_events(database, "submission-submitted")) == before


def test_approval_without_committee_then_committee_activation_and_dedupe(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P34N3")
    version = prepare_review_ready(app, world, database)
    version_id = version["id"]
    approve_normally(app, database, world, version_id)

    with database.read_session() as session:
        assert session.scalar(select(func.count()).select_from(SubmissionAccessGrant)) == 0
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        thesis = session.get(Thesis, world.thesis_id)
        call = session.get(DefenceCall, world.ordinary_call_id)
        assert thesis is not None and call is not None
    approved_events = template_events(database, "submission-approved")
    assert len(approved_events) == 1
    assert approved_events[0]["recipient"] == world.student_email
    assert approved_events[0]["variables"]["approved_at"]
    assert len(template_events(database, "submission-dossier-available")) == 0

    committee_teachers = make_committee_teachers(database, "p34n3")
    # Make the first committee teacher the requester/actor to verify actor-silence.
    _teacher_id, requester_user_id = teacher_identity(database, committee_teachers[0]["email"])
    now = utc_now()
    service = CommitteeService(database)
    target = CommitteeTarget(
        attempt_id=world.attempt_id,
        thesis_id=world.thesis_id,
        term_id=world.submission.world.term1_id,
        call_id=world.ordinary_call_id,
        degree_level="UNDERGRADUATE",
        degree_ids=frozenset({world.degree_id}),
        area_ids=frozenset({world.submission.world.area_id}),
        main_area_id=world.submission.world.area_id,
        supervisor_teacher_ids=frozenset({world.submission.world.teacher_id}),
    )
    planned = tuple(
        PlannedMember(
            teacher_id=item["teacher_id"],
            role=CommitteeMemberRole(item["role"]),
            full_time_snapshot=True,
            area_ids=(),
            degree_ids=(),
            service_count=0,
            weighted_load=Decimal("0"),
            rule_trace={},
        )
        for item in committee_teachers
    )
    with database.write_session() as session:
        run = CommitteeRun(
            call_id=world.ordinary_call_id,
            term_id=world.submission.world.term1_id,
            scope=CommitteeRunScope.SINGLE_ATTEMPT.value,
            trigger=CommitteeRunTrigger.MAIN.value,
            status=CommitteeRunStatus.COMPLETED.value,
            started_at=now,
            completed_at=now,
            requested_by_user_id=requester_user_id,
            created_at=now,
            updated_at=now,
        )
        session.add(run)
        session.flush()
        committee = service._write_committee(
            session,
            run=run,
            target=target,
            members=planned,
            reused_from_committee_id=None,
            actor=None,
            context=None,
            audit_action="committee.reuse.accepted",
        )
        committee_id = committee.id
        session.flush()

    with database.read_session() as session:
        grants = list(
            session.scalars(
                select(SubmissionAccessGrant).where(
                    SubmissionAccessGrant.submission_version_id == version_id
                )
            ).all()
        )
        assert len(grants) == 3
        created_audits = list(
            session.scalars(
                select(AuditEvent).where(
                    AuditEvent.action == "submission.access_grant.created",
                    AuditEvent.after_json.like('%"COMMITTEE_CREATED"%'),
                )
            ).all()
        )
        assert len(created_audits) == 3
        assert all(grant.source_committee_id == committee_id for grant in grants)
    dossier_events = template_events(database, "submission-dossier-available")
    assert len(dossier_events) == 2
    actor_person_id = person_id_for_email(database, committee_teachers[0]["email"])
    assert all(event["recipient"] != committee_teachers[0]["email"] for event in dossier_events)
    assert {event["recipient"] for event in dossier_events} == {
        committee_teachers[1]["email"],
        committee_teachers[2]["email"],
    }
    for event in dossier_events:
        assert actor_person_id not in json.dumps(event)
        assert event["variables"]["thesis_title"] == thesis.title
        assert event["variables"]["call_name"] == call.name

    # Re-running sync for the same committee creates no duplicates.
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        committee = session.get(Committee, committee_id)
        stored_version = session.get(SubmissionVersion, version_id)
        assert attempt is not None and committee is not None and stored_version is not None
        sync_grants_for_committee(
            session,
            attempt=attempt,
            version=stored_version,
            committee=committee,
            actor_user_id=requester_user_id,
            at=utc_now(),
            reason="COMMITTEE_CREATED",
        )
    from backend.modules.dossier.hooks import sync_committee_activation_dossier

    with database.write_session() as session:
        sync_committee_activation_dossier(
            session,
            attempt_id=world.attempt_id,
            committee=session.get(Committee, committee_id),
            actor_user_id=requester_user_id,
            request_id=None,
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(SubmissionAccessGrant)
                .where(SubmissionAccessGrant.submission_version_id == version_id)
            )
            == 3
        )
    assert len(template_events(database, "submission-dossier-available")) == 2


def test_expiry_notifications_are_consolidated_and_include_appointment_note(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P34N4")
    upload_submission_version(app, world)
    committee_teachers = make_committee_teachers(database, "p34n4")[:2]
    # Overlap the current approver and one committee member.
    committee_id = add_committee(
        database,
        attempt_id=world.attempt_id,
        term_id=world.submission.world.term1_id,
        call_id=world.ordinary_call_id,
        members=[
            (world.submission.world.teacher_id, CommitteeMemberRole.PRESIDENT),
            (committee_teachers[0]["teacher_id"], CommitteeMemberRole.FIRST_VOCAL),
            (committee_teachers[1]["teacher_id"], CommitteeMemberRole.SECOND_VOCAL),
        ],
    )
    appointment_id, slot_id, room_id = add_appointment(
        database,
        attempt_id=world.attempt_id,
        committee_id=committee_id,
        call_id=world.ordinary_call_id,
        room_code="P34-EXPIRY",
        room_name="Expiry room",
    )
    now = utc_now().replace(microsecond=0)
    deadline = now - timedelta(hours=1)
    set_deadline(database, world.ordinary_call_id, deadline)
    set_cutover(database, now - timedelta(days=2))
    worker = EnrollmentDeadlineWorker(
        database,
        notifications=AttemptLifecycleNotifications(timezone="Europe/Andorra"),
    )
    summary = worker.process_once(now=now)
    assert summary.processed_attempts == 1
    assert summary.cancelled_appointments == 1

    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None and attempt.status == ThesisAttemptStatus.EXPIRED.value
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == DefenceAppointmentState.CANCELLED.value
        assert appointment.cancelled_by_user_id is None
        assert appointment.cancel_reason == "SUBMISSION_DEADLINE_EXPIRED"
        assert session.get(Committee, committee_id) is not None
        slot = appointment.slot_id
        assert slot == slot_id and appointment.room_id == room_id

    expired_events = template_events(database, "submission-deadline-expired")
    # Student + approver (also committee member) + two other committee members.
    assert len(expired_events) == 4
    recipients = {event["recipient"] for event in expired_events}
    assert recipients == {
        world.student_email,
        world.teacher_email,
        committee_teachers[0]["email"],
        committee_teachers[1]["email"],
    }
    from backend.modules.reference.models import Room

    with database.read_session() as session:
        slot_row = session.get(DefenceSlot, slot_id)
        room_row = session.get(Room, room_id)
        assert slot_row is not None and room_row is not None
        date_text = slot_row.slot_date.isoformat()
        assert room_row.name == "Expiry room"
    for event in expired_events:
        note = str(event["variables"]["appointment_note"])
        assert date_text in note
        assert "09:00" in note and "10:00" in note
        assert "Expiry room" in note
        if event["locale"] == "en":
            assert note == (
                f"The defence scheduled for {date_text}, from 09:00 to 10:00, "
                "in Expiry room was cancelled."
            )
        else:
            assert note == (
                f"La defensa prevista per al {date_text}, de 09:00 a 10:00, "
                "a Expiry room ha estat cancel·lada."
            )
    assert template_events(database, "defence-appointment-cancelled") == []

    # Repeat worker run creates nothing new.
    summary_again = worker.process_once(now=now)
    assert summary_again.processed_attempts == 0
    assert len(template_events(database, "submission-deadline-expired")) == 4


def test_exceptional_approval_from_expired_reconciles_and_uses_approval_path(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P34N5")
    version = prepare_review_ready(app, world, database)
    version_id = version["id"]
    committee_teachers = make_committee_teachers(database, "p34n5")
    committee_id = add_committee(
        database,
        attempt_id=world.attempt_id,
        term_id=world.submission.world.term1_id,
        call_id=world.ordinary_call_id,
        members=[
            (item["teacher_id"], CommitteeMemberRole(item["role"])) for item in committee_teachers
        ],
    )
    appointment_id, _slot_id, _room_id = add_appointment(
        database,
        attempt_id=world.attempt_id,
        committee_id=committee_id,
        call_id=world.ordinary_call_id,
        room_code="P34-RECON",
        room_name="Reconciliation room",
    )
    now = utc_now().replace(microsecond=0)
    deadline = now - timedelta(hours=1)
    set_deadline(database, world.ordinary_call_id, deadline)
    set_cutover(database, now - timedelta(days=2))
    worker = EnrollmentDeadlineWorker(
        database,
        notifications=AttemptLifecycleNotifications(),
    )
    worker.process_once(now=now)
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.EXPIRED.value
        assert attempt.additional_call_eligible_at is not None
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == DefenceAppointmentState.CANCELLED.value
        expected_version = attempt.version

    make_vice(database, email="p34n5.vice@example.com")
    app.state.review_service._clock = lambda: utc_now()
    try:
        with logged_in_client(app, "p34n5.vice@example.com", PASSWORD) as vice:
            review = vice.get(f"/api/v1/submission-versions/{version_id}/exceptional-review")
            assert review.status_code == 200, review.text
            response = vice.post(
                f"/api/v1/submission-versions/{version_id}/exceptional-approval",
                headers=csrf(vice),
                json={
                    "reason_category": "APPROVER_UNAVAILABLE",
                    "reason": "Deadline passed during approver absence.",
                    "expected_attempt_version": expected_version,
                },
            )
            assert response.status_code == 200, response.text
            result = response.json()
            assert result["approval_kind"] == "EXCEPTIONAL"
            assert result["attempt_status"] == "APPROVED_FOR_DEFENCE"
    finally:
        app.state.review_service._clock = None

    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
        assert attempt.additional_call_eligible_at is None
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        assert appointment.state == DefenceAppointmentState.CANCELLED.value
        assert appointment.cancel_reason == "SUBMISSION_DEADLINE_EXPIRED"
        exception = session.scalar(
            select(ExceptionalApproval).where(
                ExceptionalApproval.submission_version_id == version_id
            )
        )
        assert exception is not None
        grants = list(
            session.scalars(
                select(SubmissionAccessGrant).where(
                    SubmissionAccessGrant.submission_version_id == version_id
                )
            ).all()
        )
        assert len(grants) == 3
        assert all(grant.revoked_at is None for grant in grants)
        reconciled = list(
            session.scalars(
                select(AuditEvent).where(
                    AuditEvent.action == "submission.exceptional_approval.reconciled"
                )
            ).all()
        )
        assert len(reconciled) == 1
        after = json.loads(reconciled[0].after_json or "{}")
        assert after["attempt_id"] == world.attempt_id
        assert after["exceptional_approval_id"] == exception.id
        assert after["additional_call_eligible_at"] is None
        assert appointment_id in after["cancelled_appointment_ids"]
        assert reconciled[0].actor_user_id == exception.approved_by_user_id

        # Direct replay is idempotent.
        reconcile_exceptional_approval(session, attempt)
        session.flush()
        reconciled_again = list(
            session.scalars(
                select(AuditEvent).where(
                    AuditEvent.action == "submission.exceptional_approval.reconciled"
                )
            ).all()
        )
        assert len(reconciled_again) == 1

    approved_events = template_events(database, "submission-approved")
    assert len(approved_events) == 1
    assert approved_events[0]["recipient"] == world.student_email
    dossier_events = template_events(database, "submission-dossier-available")
    assert len(dossier_events) == 3
    assert {event["recipient"] for event in dossier_events} == {
        item["email"] for item in committee_teachers
    }
    # One expiry notification per canonical person from expiry remains; no duplicates.
    assert len(template_events(database, "submission-deadline-expired")) == 5
    assert len(template_events(database, "submission-submitted")) == 1

    # Dossier works through the same grant path after exceptional approval.
    first = committee_teachers[0]
    with logged_in_client(app, first["email"], first["password"]) as client:
        dossier = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert dossier.status_code == 200, dossier.text
        assert dossier.json()["version"]["id"] == version_id
        assert dossier.json()["appointment"] is None
