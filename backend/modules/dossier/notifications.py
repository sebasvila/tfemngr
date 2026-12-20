"""P3.4 submission, dossier, and expiry notification event helpers."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.committees.models import Committee
from backend.modules.dossier.formatting import format_school_datetime
from backend.modules.dossier.grants import active_committee_for_attempt, committee_members
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.notifications.contracts import EmailLocale
from backend.modules.notifications.templates import (
    SUBMISSION_APPROVED_TEMPLATE,
    SUBMISSION_DEADLINE_EXPIRED_TEMPLATE,
    SUBMISSION_DOSSIER_AVAILABLE_TEMPLATE,
    SUBMISSION_SUBMITTED_TEMPLATE,
)
from backend.modules.notifications.workflow import (
    Recipient,
    notify,
    person_id_for_user,
    recipient_for_student,
    recipient_for_teacher,
)
from backend.modules.reference.models import DefenceCall, DefenceSlot, Room
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.submissions.models import Submission, SubmissionVersion
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.shared.domain import ThesisSupervisorRole
from backend.shared.time import as_utc

_APPROVER_ROLES = (
    ThesisSupervisorRole.ADVISOR.value,
    ThesisSupervisorRole.TUTOR.value,
)


def current_approver_teacher_id(session: Session, attempt: ThesisAttempt) -> str | None:
    return session.scalar(
        select(ThesisSupervisor.teacher_id)
        .where(
            ThesisSupervisor.thesis_id == attempt.thesis_id,
            ThesisSupervisor.teacher_id.is_not(None),
            ThesisSupervisor.role.in_(_APPROVER_ROLES),
        )
        .order_by(ThesisSupervisor.role, ThesisSupervisor.id)
        .limit(1)
    )


def _committee_recipients(session: Session, committee: Committee) -> list[Recipient]:
    recipients: dict[str, Recipient] = {}
    for member in committee_members(session, committee.id):
        recipient = recipient_for_teacher(session, member.teacher_id)
        if recipient is not None:
            recipients.setdefault(recipient.person_id, recipient)
    return list(recipients.values())


def _thesis_and_call(
    session: Session,
    attempt: ThesisAttempt,
) -> tuple[Thesis | None, DefenceCall | None]:
    thesis = session.get(Thesis, attempt.thesis_id)
    call = session.get(DefenceCall, attempt.call_id)
    return thesis, call


def enqueue_submission_submitted(
    session: Session,
    *,
    version: SubmissionVersion,
    previous_version_id: str | None,
    actor_user_id: str | None,
    at: datetime,
    timezone: str = "Europe/Andorra",
    max_attempts: int = 6,
) -> None:
    del previous_version_id, at
    submission = session.get(Submission, version.submission_id)
    if submission is None:
        return
    attempt = session.get(ThesisAttempt, submission.attempt_id)
    if attempt is None:
        return
    thesis, call = _thesis_and_call(session, attempt)
    if thesis is None or call is None:
        return
    teacher_id = current_approver_teacher_id(session, attempt)
    if teacher_id is None:
        return
    recipient = recipient_for_teacher(session, teacher_id)
    if recipient is None:
        return
    variables = {
        "thesis_title": thesis.title,
        "call_name": call.name,
        "version_number": str(version.version_number),
        "submission_deadline": format_school_datetime(call.submission_deadline, timezone),
    }
    notify(
        session,
        recipient=recipient,
        template=SUBMISSION_SUBMITTED_TEMPLATE,
        variables=variables,
        dedupe_key=f"submission-submitted:{version.id}:{recipient.person_id}",
        aggregate_type="submission_version",
        aggregate_id=version.id,
        request_id=None,
        exclude_person_id=person_id_for_user(session, actor_user_id),
        max_attempts=max_attempts,
    )


def enqueue_submission_approved(
    session: Session,
    *,
    attempt: ThesisAttempt,
    version: SubmissionVersion,
    actor_user_id: str | None,
    at: datetime,
    request_id: str | None = None,
    timezone: str = "Europe/Andorra",
    max_attempts: int = 6,
) -> set[str]:
    """Queue the student approval message; return person IDs that received it."""

    thesis, call = _thesis_and_call(session, attempt)
    if thesis is None or call is None:
        return set()
    recipient = recipient_for_student(session, attempt.student_id)
    if recipient is None:
        return set()
    variables = {
        "thesis_title": thesis.title,
        "call_name": call.name,
        "approved_at": format_school_datetime(at, timezone),
    }
    event = notify(
        session,
        recipient=recipient,
        template=SUBMISSION_APPROVED_TEMPLATE,
        variables=variables,
        dedupe_key=f"submission-approved:{version.id}:{recipient.person_id}",
        aggregate_type="submission_version",
        aggregate_id=version.id,
        request_id=request_id,
        exclude_person_id=person_id_for_user(session, actor_user_id),
        max_attempts=max_attempts,
    )
    return {recipient.person_id} if event is not None else set()


def enqueue_dossier_available(
    session: Session,
    *,
    attempt: ThesisAttempt,
    version: SubmissionVersion,
    committee: Committee,
    actor_user_id: str | None,
    request_id: str | None = None,
    timezone: str = "Europe/Andorra",
    max_attempts: int = 6,
    skip_person_ids: set[str] | None = None,
) -> int:
    thesis, call = _thesis_and_call(session, attempt)
    if thesis is None or call is None:
        return 0
    skip = set(skip_person_ids or set())
    actor_person_id = person_id_for_user(session, actor_user_id)
    variables = {"thesis_title": thesis.title, "call_name": call.name}
    queued = 0
    for recipient in _committee_recipients(session, committee):
        if recipient.person_id in skip or recipient.person_id == actor_person_id:
            continue
        event = notify(
            session,
            recipient=recipient,
            template=SUBMISSION_DOSSIER_AVAILABLE_TEMPLATE,
            variables=variables,
            dedupe_key=(
                f"submission-dossier-available:{version.id}:{committee.id}:{recipient.person_id}"
            ),
            aggregate_type="submission_version",
            aggregate_id=version.id,
            request_id=request_id,
            max_attempts=max_attempts,
        )
        if event is not None:
            queued += 1
    return queued


def _appointment_note(
    session: Session,
    cancelled_appointment_ids: list[str],
    locale: EmailLocale,
) -> str:
    if not cancelled_appointment_ids:
        return ""
    appointment = session.scalar(
        select(DefenceAppointment)
        .where(DefenceAppointment.id.in_(cancelled_appointment_ids))
        .order_by(DefenceAppointment.id)
        .limit(1)
    )
    if appointment is None:
        return ""
    slot = session.get(DefenceSlot, appointment.slot_id)
    room = session.get(Room, appointment.room_id)
    if slot is None or room is None:
        return ""
    date_text = slot.slot_date.isoformat()
    start_text = slot.start_time.strftime("%H:%M")
    end_text = slot.end_time.strftime("%H:%M")
    if locale is EmailLocale.CA:
        return (
            f"La defensa prevista per al {date_text}, de {start_text} a {end_text}, "
            f"a {room.name} ha estat cancel·lada."
        )
    return (
        f"The defence scheduled for {date_text}, from {start_text} to {end_text}, "
        f"in {room.name} was cancelled."
    )


def enqueue_attempt_expired_notifications(
    session: Session,
    *,
    attempt: ThesisAttempt,
    cancelled_appointment_ids: list[str],
    effective_at: datetime,
    request_id: str | None = None,
    timezone: str = "Europe/Andorra",
    max_attempts: int = 6,
) -> int:
    thesis, call = _thesis_and_call(session, attempt)
    if thesis is None or call is None:
        return 0
    recipients: dict[str, Recipient] = {}

    def add(recipient: Recipient | None) -> None:
        if recipient is not None:
            recipients.setdefault(recipient.person_id, recipient)

    add(recipient_for_student(session, attempt.student_id))
    teacher_id = current_approver_teacher_id(session, attempt)
    if teacher_id is not None:
        add(recipient_for_teacher(session, teacher_id))
    committee = active_committee_for_attempt(session, attempt.id)
    if committee is not None:
        for recipient in _committee_recipients(session, committee):
            add(recipient)
    deadline = as_utc(call.submission_deadline)
    deadline_iso = deadline.isoformat()
    deadline_text = format_school_datetime(deadline, timezone)
    queued = 0
    for recipient in recipients.values():
        variables = {
            "thesis_title": thesis.title,
            "call_name": call.name,
            "submission_deadline": deadline_text,
            "appointment_note": _appointment_note(
                session,
                cancelled_appointment_ids,
                recipient.locale,
            ),
        }
        event = notify(
            session,
            recipient=recipient,
            template=SUBMISSION_DEADLINE_EXPIRED_TEMPLATE,
            variables=variables,
            dedupe_key=(
                f"submission-deadline-expired:{attempt.id}:{recipient.person_id}:{deadline_iso}"
            ),
            aggregate_type="thesis_attempt",
            aggregate_id=attempt.id,
            request_id=request_id,
            max_attempts=max_attempts,
        )
        if event is not None:
            queued += 1
    del effective_at
    return queued


__all__ = [
    "current_approver_teacher_id",
    "enqueue_attempt_expired_notifications",
    "enqueue_dossier_available",
    "enqueue_submission_approved",
    "enqueue_submission_submitted",
]
