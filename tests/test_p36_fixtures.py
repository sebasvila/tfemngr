"""P3.6 fixture file, metadata, verification, and time-probe tests."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

import pytest
from sqlalchemy import func, select

from backend.cli.fixtures.context import actor_for, build_context
from backend.cli.fixtures.files import (
    synthetic_auxiliary_zip,
    synthetic_pdf,
)
from backend.cli.fixtures.scenarios import apply_scenario
from backend.cli.fixtures.verify import run_checks
from backend.config import Settings
from backend.modules.admin.models import FoundationSetting
from backend.modules.committees.models import CommitteeMember
from backend.modules.dossier.hooks import AttemptLifecycleNotifications
from backend.modules.dossier.models import SubmissionAccessGrant
from backend.modules.enrolment.deadlines import DEADLINE_CUTOVER_KEY, EnrollmentDeadlineWorker
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.models import User
from backend.modules.notifications.models import OutboxEvent
from backend.modules.people.models import Person, Teacher
from backend.modules.reference.models import DefenceCall
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.modules.submissions.storage import LocalContentAddressedStorage
from backend.modules.theses.models import Thesis
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException
from backend.shared.domain import CommitteeMemberRole


def test_synthetic_fixture_files_are_deterministic_and_key_scoped() -> None:
    pdf_a = synthetic_pdf("HV-key-a")
    pdf_b = synthetic_pdf("HV-key-b")
    assert pdf_a.content == synthetic_pdf("HV-key-a").content
    assert pdf_a.sha256 == synthetic_pdf("HV-key-a").sha256
    assert pdf_a.sha256 != pdf_b.sha256
    assert pdf_a.content.startswith(b"%PDF-1.4") and b"%%EOF" in pdf_a.content[-1024:]
    zip_a = synthetic_auxiliary_zip("HV-key-a")
    zip_b = synthetic_auxiliary_zip("HV-key-b")
    assert zip_a.content == synthetic_auxiliary_zip("HV-key-a").content
    assert zip_a.sha256 != zip_b.sha256
    assert zip_a.content.startswith(b"PK\x03\x04")
    for exact in (512, 4096):
        pdf = synthetic_pdf("HV-key-a", exact_size=exact)
        assert len(pdf.content) == exact and pdf.size_bytes == exact
        archive = synthetic_auxiliary_zip("HV-key-a", exact_size=exact)
        assert len(archive.content) == exact and archive.size_bytes == exact


@pytest.mark.parametrize(
    ("name", "title"),
    [
        ("submission-review", "[HV submission-review] Single-degree thesis"),
        ("submission-approved", "[HV submission-approved] Single-degree thesis"),
        ("submission-expired", "[HV submission-expired] Single-degree thesis"),
        (
            "submission-ddst-additional",
            "[HV submission-ddst-additional] Double-degree thesis",
        ),
    ],
)
def test_phase3_scenarios_persist_verified_files_and_idempotent_manifest(
    name: str,
    title: str,
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    from backend.modules.committees import service as committee_service
    from backend.modules.scheduling.service import SchedulingService

    anchor = date(2026, 11, 21)
    fixed_now = datetime.combine(anchor, time(12, 0), tzinfo=UTC)
    monkeypatch.setattr(committee_service, "utc_now", lambda: fixed_now)
    monkeypatch.setattr(SchedulingService, "_now", lambda _self: fixed_now)
    monkeypatch.setattr(
        "backend.modules.scheduling.execution.utc_now",
        lambda: fixed_now,
    )
    context = build_context(
        database,
        app_settings,
        actor_login="admin",
        anchor=anchor,
    )
    ids = apply_scenario(context, name)
    assert ids["scenario"] == name
    assert ids["submission"] and ids["version"] and ids["manuscript_file"]

    with database.read_session() as session:
        thesis = session.scalar(select(Thesis).where(Thesis.title == title))
        assert thesis is not None
        if "additional_attempt" in ids:
            attempt = session.get(ThesisAttempt, ids["additional_attempt"])
        else:
            attempt = session.scalar(
                select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis.id)
            )
        assert attempt is not None
        submission = session.scalar(select(Submission).where(Submission.attempt_id == attempt.id))
        assert submission is not None and submission.id == ids["submission"]
        versions = list(
            session.scalars(
                select(SubmissionVersion).where(SubmissionVersion.submission_id == submission.id)
            ).all()
        )
        files = list(
            session.scalars(
                select(FileObject).where(
                    FileObject.submission_version_id.in_([row.id for row in versions])
                )
            ).all()
        )
        assert files
        stored = LocalContentAddressedStorage(app_settings.files_root)
        for row in files:
            assert stored.verify_object(
                row.storage_key,
                expected_size=row.size_bytes,
                expected_sha256=row.sha256,
            )

        def assert_file(
            version_id: str,
            kind: str,
            expected: object,
        ) -> None:
            row = next(
                item
                for item in files
                if item.submission_version_id == version_id and item.file_kind == kind
            )
            assert row.sha256 == expected.sha256
            assert row.size_bytes == expected.size_bytes
            assert row.original_filename == expected.filename
            assert row.media_type == expected.media_type

        if name == "submission-review":
            active_version = next(row for row in versions if row.status == "ACTIVE")
            prior_version = next(row for row in versions if row.status == "SUPERSEDED")
            assert len(versions) == 2
            assert_file(prior_version.id, "MANUSCRIPT", synthetic_pdf("HV-submission-review-v1"))
            assert_file(
                active_version.id,
                "MANUSCRIPT",
                synthetic_pdf("HV-submission-review-v2"),
            )
            assert_file(
                active_version.id,
                "AUXILIARY",
                synthetic_auxiliary_zip("HV-submission-review-v2"),
            )
        elif name == "submission-approved":
            assert len(versions) == 1
            assert_file(versions[0].id, "MANUSCRIPT", synthetic_pdf("HV-submission-approved-v1"))
            assert_file(
                versions[0].id,
                "AUXILIARY",
                synthetic_auxiliary_zip("HV-submission-approved-v1"),
            )
        elif name == "submission-expired":
            assert len(versions) == 1
            assert_file(versions[0].id, "MANUSCRIPT", synthetic_pdf("HV-submission-expired-v1"))
        elif name == "submission-ddst-additional":
            assert len(versions) == 1
            assert_file(
                versions[0].id,
                "MANUSCRIPT",
                synthetic_pdf("HV-submission-ddst-additional-v1"),
            )
        if name == "submission-expired":
            call = session.get(DefenceCall, attempt.call_id)
            assert call is not None
            assert attempt.status == "EXPIRED"
            assert attempt.expired_at == call.submission_deadline
            assert attempt.additional_call_eligible_at == call.submission_deadline
            appointment = session.scalar(
                select(DefenceAppointment).where(DefenceAppointment.attempt_id == attempt.id)
            )
            assert appointment is not None
            assert appointment.state == "CANCELLED"
            assert appointment.cancel_reason == "SUBMISSION_DEADLINE_EXPIRED"
        if name in {"submission-approved", "submission-ddst-additional"}:
            assert attempt.status == "APPROVED_FOR_DEFENCE"
            grants = int(
                session.scalar(
                    select(func.count())
                    .select_from(SubmissionAccessGrant)
                    .where(SubmissionAccessGrant.attempt_id == attempt.id)
                )
                or 0
            )
            assert grants == 3

        counts_before = (
            session.scalar(select(func.count()).select_from(Submission)),
            session.scalar(select(func.count()).select_from(SubmissionVersion)),
            session.scalar(select(func.count()).select_from(FileObject)),
            session.scalar(select(func.count()).select_from(OutboxEvent)),
        )

    results = run_checks(context)
    failed = [result for result in results if not result.ok]
    assert not failed, failed
    storage = LocalContentAddressedStorage(app_settings.files_root)
    assert list(storage.iter_temp_files()) == []

    again = apply_scenario(context, name)
    for key, value in ids.items():
        assert again[key] == value
    with database.read_session() as session:
        counts_after = (
            session.scalar(select(func.count()).select_from(Submission)),
            session.scalar(select(func.count()).select_from(SubmissionVersion)),
            session.scalar(select(func.count()).select_from(FileObject)),
            session.scalar(select(func.count()).select_from(OutboxEvent)),
        )
    assert counts_after == counts_before


def _run_phase3_scenario(
    database: Database,
    app_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    *,
    name: str,
    anchor: date = date(2026, 11, 21),
):
    from backend.modules.committees import service as committee_service
    from backend.modules.scheduling.service import SchedulingService

    fixed_now = datetime.combine(anchor, time(12, 0), tzinfo=UTC)
    monkeypatch.setattr(committee_service, "utc_now", lambda: fixed_now)
    monkeypatch.setattr(SchedulingService, "_now", lambda _self: fixed_now)
    monkeypatch.setattr(
        "backend.modules.scheduling.execution.utc_now",
        lambda: fixed_now,
    )
    context = build_context(database, app_settings, actor_login="admin", anchor=anchor)
    ids = apply_scenario(context, name)
    return context, ids


def test_fixture_approved_dossier_visibility_and_content_boundaries(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    context, ids = _run_phase3_scenario(
        database,
        app_settings,
        monkeypatch,
        name="submission-approved",
    )
    attempt_id = ids["attempt"]
    with database.read_session() as session:
        committee_member = session.scalar(
            select(CommitteeMember)
            .where(CommitteeMember.committee_id == ids["committee"])
            .order_by(CommitteeMember.id)
        )
        assert committee_member is not None
        login = session.scalar(
            select(User.login_id)
            .join(Person, Person.id == User.person_id)
            .join(Teacher, Teacher.person_id == Person.id)
            .where(Teacher.id == committee_member.teacher_id)
        )
        assert login

    dossier = context.dossier.get_dossier(
        actor_for(context, str(login)),
        attempt_id,
        context.request,
    )
    assert dossier.attempt_id == attempt_id
    assert dossier.version.status == "ACTIVE"
    assert dossier.version.approved_at is not None
    assert {item.file_kind for item in dossier.version.files} == {
        "MANUSCRIPT",
        "AUXILIARY",
    }
    assert dossier.private_notice is not None
    assert dossier.private_notice.content == "Approved private notice for the current committee"
    assert dossier.private_notice.frozen_at is not None
    assert dossier.appointment is not None
    assert dossier.appointment.state == "CONFIRMED"
    payload = dossier.model_dump()
    assert "checks" not in payload
    assert "evaluation" not in payload
    assert "evaluations" not in payload
    assert "evaluation" not in dossier.version.model_dump()
    assert "checks" not in dossier.version.model_dump()

    with pytest.raises(ProblemException) as exc:
        context.dossier.get_dossier(
            actor_for(context, "stud1"),
            attempt_id,
            context.request,
        )
    assert exc.value.status_code == 403


def test_fixture_expired_scenario_dossier_is_not_available(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    context, ids = _run_phase3_scenario(
        database,
        app_settings,
        monkeypatch,
        name="submission-expired",
    )
    attempt_id = ids["attempt"]
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None and attempt.status == "EXPIRED"
        committee_member = session.scalar(
            select(CommitteeMember).where(CommitteeMember.committee_id == ids["committee"])
        )
        assert committee_member is not None
        login = session.scalar(
            select(User.login_id)
            .join(Person, Person.id == User.person_id)
            .join(Teacher, Teacher.person_id == Person.id)
            .where(Teacher.id == committee_member.teacher_id)
        )
        assert login
    with pytest.raises(ProblemException) as exc:
        context.dossier.get_dossier(
            actor_for(context, str(login)),
            attempt_id,
            context.request,
        )
    assert exc.value.status_code == 404
    assert exc.value.code is ErrorCode.SUBMISSION_DOSSIER_NOT_AVAILABLE


def test_fixture_expiry_clock_probes_before_at_and_after_deadline(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    context, ids = _run_phase3_scenario(
        database,
        app_settings,
        monkeypatch,
        name="submission-review",
    )
    attempt_id = ids["attempt"]
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        call = session.get(DefenceCall, attempt.call_id)
        assert call is not None
        deadline = call.submission_deadline.astimezone(UTC)
        assert attempt.status == "UNDER_REVIEW"
        teachers = list(session.scalars(select(Teacher).limit(3)).all())
        assert len(teachers) == 3
        teacher_ids = [row.id for row in teachers]
    from tests.p34_support import add_appointment, add_committee

    committee_id = add_committee(
        database,
        attempt_id=attempt_id,
        term_id=attempt.term_id,
        call_id=attempt.call_id,
        members=[
            (teacher_ids[0], CommitteeMemberRole.PRESIDENT),
            (teacher_ids[1], CommitteeMemberRole.FIRST_VOCAL),
            (teacher_ids[2], CommitteeMemberRole.SECOND_VOCAL),
        ],
    )
    appointment_id, _slot_id, _room_id = add_appointment(
        database,
        attempt_id=attempt_id,
        committee_id=committee_id,
        call_id=attempt.call_id,
        state="CONFIRMED",
        room_code="P36-PROBE-ROOM",
        room_name="P36 probe room",
    )
    with database.write_session() as session:
        setting = session.scalar(
            select(FoundationSetting).where(FoundationSetting.key == DEADLINE_CUTOVER_KEY)
        )
        if setting is None:
            setting = FoundationSetting(
                key=DEADLINE_CUTOVER_KEY,
                value=(deadline - timedelta(days=1)).isoformat(),
                description="P3.6 expiry probe cutover",
            )
            session.add(setting)
        else:
            setting.value = (deadline - timedelta(days=1)).isoformat()

    def attempt_state() -> tuple[str, datetime | None, datetime | None]:
        with database.read_session() as session:
            row = session.get(ThesisAttempt, attempt_id)
            assert row is not None
            return row.status, row.expired_at, row.additional_call_eligible_at

    def appointment_state() -> tuple[str, str | None]:
        with database.read_session() as session:
            row = session.get(DefenceAppointment, appointment_id)
            assert row is not None
            return row.state, row.cancel_reason

    notifications = AttemptLifecycleNotifications(
        timezone=context.settings.timezone,
        max_attempts=context.settings.outbox_max_attempts,
    )
    before = EnrollmentDeadlineWorker(
        database,
        batch_size=10,
        clock=lambda: deadline - timedelta(seconds=1),
        notifications=notifications,
    ).process_once()
    assert before.processed_attempts == 0
    assert before.expired_attempt_ids == []
    assert attempt_state()[0] == "UNDER_REVIEW"
    assert appointment_state()[0] == "CONFIRMED"

    at_deadline = EnrollmentDeadlineWorker(
        database,
        batch_size=10,
        clock=lambda: deadline,
        notifications=notifications,
    ).process_once()
    assert at_deadline.processed_attempts == 1
    assert at_deadline.expired_attempt_ids == [attempt_id]
    status, expired_at, eligible_at = attempt_state()
    assert status == "EXPIRED"
    assert expired_at is not None and expired_at.astimezone(UTC) == deadline
    assert eligible_at is not None and eligible_at.astimezone(UTC) == deadline
    state, reason = appointment_state()
    assert state == "CANCELLED"
    assert reason == "SUBMISSION_DEADLINE_EXPIRED"
    with database.read_session() as session:
        outbox_before = int(session.scalar(select(func.count()).select_from(OutboxEvent)) or 0)

    after = EnrollmentDeadlineWorker(
        database,
        batch_size=10,
        clock=lambda: deadline + timedelta(seconds=1),
        notifications=notifications,
    ).process_once()
    assert after.processed_attempts == 0
    assert after.expired_attempt_ids == []
    assert after.cancelled_appointments == 0
    assert attempt_state()[0] == "EXPIRED"
    with database.read_session() as session:
        outbox_after = int(session.scalar(select(func.count()).select_from(OutboxEvent)) or 0)
    assert outbox_after == outbox_before
    assert outbox_after > 0
