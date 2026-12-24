"""Calendar projection, revision tracking, and RFC 5545 export for the teacher agenda."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.committees.models import CommitteeMember
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.people import repository as people_repository
from backend.modules.reference.models import DefenceCall, DefenceSlot, Room
from backend.modules.scheduling.models import (
    DefenceAppointment,
    DefenceCalendarEvent,
    DefenceCalendarParticipant,
)
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.shared.domain import (
    DefenceAppointmentState,
    DefenceCalendarRoleKind,
    ThesisSupervisorRole,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.time import as_utc, utc_now

AGENDA_WINDOW_DAYS = 30
CALENDAR_FILENAME = "tfe-duty-agenda.ics"
CALENDAR_PRODID = "-//OficinaTFE//Teacher TFE duty agenda//EN"
SUPERVISOR_ROLE_PRIORITY = (
    ThesisSupervisorRole.ADVISOR.value,
    ThesisSupervisorRole.CO_ADVISOR.value,
    ThesisSupervisorRole.TUTOR.value,
)
ROLE_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "PRESIDENT": "President",
        "FIRST_VOCAL": "First vocal",
        "SECOND_VOCAL": "Second vocal",
        "ADVISOR": "Advisor",
        "CO_ADVISOR": "Co-advisor",
        "TUTOR": "Tutor",
    },
    "ca": {
        "PRESIDENT": "President",
        "FIRST_VOCAL": "Primer vocal",
        "SECOND_VOCAL": "Segon vocal",
        "ADVISOR": "Director",
        "CO_ADVISOR": "Codirector",
        "TUTOR": "Tutor",
    },
}


@dataclass(frozen=True)
class AgendaEntry:
    """One confirmed teacher-duty appointment in the agenda window."""

    appointment_id: str
    attempt_id: str
    thesis_id: str
    thesis_title: str
    student_name: str
    call_id: str
    call_name: str
    slot_id: str
    slot_date: date
    start_time: time
    end_time: time
    room_id: str
    room_code: str
    room_name: str
    committee_id: str
    state: DefenceAppointmentState
    version: int
    role_kind: DefenceCalendarRoleKind | None
    role: str | None
    starts_at_utc: datetime
    ends_at_utc: datetime
    is_past: bool


@dataclass(frozen=True)
class IcsEvent:
    uid: str
    sequence: int
    status: str
    dtstamp: datetime
    dtstart: datetime | None
    dtend: datetime | None
    summary: str | None
    location: str | None
    description: str | None
    url: str | None


@dataclass(frozen=True)
class IcsDownload:
    content: str
    etag: str
    not_modified: bool
    filename: str = CALENDAR_FILENAME


def event_key_for_attempt(attempt_id: str) -> str:
    return f"defence-{attempt_id}@tfemngr"


def _latest_appointment_for_attempt(
    session: Session,
    attempt_id: str,
) -> DefenceAppointment | None:
    return session.scalar(
        select(DefenceAppointment)
        .where(DefenceAppointment.attempt_id == attempt_id)
        .order_by(DefenceAppointment.created_at.desc(), DefenceAppointment.id.desc())
        .limit(1)
    )


def _latest_appointments_by_attempt(
    session: Session,
    attempt_ids: set[str],
) -> dict[str, DefenceAppointment]:
    if not attempt_ids:
        return {}
    rows = session.scalars(
        select(DefenceAppointment)
        .where(DefenceAppointment.attempt_id.in_(attempt_ids))
        .order_by(
            DefenceAppointment.attempt_id,
            DefenceAppointment.created_at,
            DefenceAppointment.id,
        )
    ).all()
    latest: dict[str, DefenceAppointment] = {}
    for row in rows:
        latest[row.attempt_id] = row
    return latest


def _current_participant_teacher_ids(
    session: Session,
    attempt: ThesisAttempt,
    appointment: DefenceAppointment,
) -> set[str]:
    teacher_ids = set(
        session.scalars(
            select(CommitteeMember.teacher_id).where(
                CommitteeMember.committee_id == appointment.committee_id
            )
        ).all()
    )
    teacher_ids.update(
        teacher_id
        for teacher_id in session.scalars(
            select(ThesisSupervisor.teacher_id).where(
                ThesisSupervisor.thesis_id == attempt.thesis_id,
                ThesisSupervisor.teacher_id.is_not(None),
            )
        ).all()
        if teacher_id is not None
    )
    return teacher_ids


def record_defence_calendar_change(
    session: Session,
    *,
    attempt_id: str,
    changed_at: datetime | None = None,
    appointment_id: str | None = None,
) -> DefenceCalendarEvent | None:
    """Create or advance the persisted calendar event for a real defence change.

    The caller invokes this only for confirmed-appointment creation, modification,
    cancellation, expiry, or a replacement affecting a confirmed appointment.
    Provisional moves never touch the calendar revision.
    """

    appointment = (
        session.get(DefenceAppointment, appointment_id)
        if appointment_id is not None
        else _latest_appointment_for_attempt(session, attempt_id)
    )
    attempt = session.get(ThesisAttempt, attempt_id)
    if appointment is None or attempt is None:
        return None
    timestamp = as_utc(changed_at) if changed_at is not None else utc_now()
    event = session.scalar(
        select(DefenceCalendarEvent).where(DefenceCalendarEvent.attempt_id == attempt_id)
    )
    if event is None:
        event = DefenceCalendarEvent(
            id=new_uuid7_str(),
            attempt_id=attempt_id,
            event_key=event_key_for_attempt(attempt_id),
            revision=1,
            last_modified_at=timestamp,
            created_at=timestamp,
            updated_at=timestamp,
        )
        session.add(event)
        session.flush()
    else:
        event.revision += 1
        event.last_modified_at = timestamp
        event.updated_at = timestamp

    current_teacher_ids = _current_participant_teacher_ids(session, attempt, appointment)
    participants = list(
        session.scalars(
            select(DefenceCalendarParticipant).where(
                DefenceCalendarParticipant.event_id == event.id
            )
        ).all()
    )
    by_teacher = {participant.teacher_id: participant for participant in participants}
    for teacher_id in current_teacher_ids:
        participant = by_teacher.get(teacher_id)
        if participant is None:
            session.add(
                DefenceCalendarParticipant(
                    id=new_uuid7_str(),
                    event_id=event.id,
                    teacher_id=teacher_id,
                    last_appointment_id=appointment.id,
                    removed_at=None,
                    removed_revision=None,
                    created_at=timestamp,
                    updated_at=timestamp,
                )
            )
            continue
        participant.last_appointment_id = appointment.id
        participant.removed_at = None
        participant.removed_revision = None
        participant.updated_at = timestamp
    for teacher_id, participant in by_teacher.items():
        if teacher_id in current_teacher_ids:
            continue
        if participant.removed_at is not None:
            continue
        participant.removed_at = timestamp
        participant.removed_revision = event.revision
        if participant.last_appointment_id is None:
            participant.last_appointment_id = appointment.id
        participant.updated_at = timestamp
    session.flush()
    return event


def _load_appointment_context(
    session: Session,
    appointments: list[DefenceAppointment],
) -> tuple[
    dict[str, ThesisAttempt],
    dict[str, Thesis],
    dict[str, str],
    dict[str, DefenceCall],
    dict[str, DefenceSlot],
    dict[str, Room],
]:
    attempt_ids = {row.attempt_id for row in appointments}
    attempts = {
        row.id: row
        for row in session.scalars(
            select(ThesisAttempt).where(ThesisAttempt.id.in_(attempt_ids))
        ).all()
    }
    thesis_ids = {attempt.thesis_id for attempt in attempts.values()}
    theses = (
        {
            row.id: row
            for row in session.scalars(select(Thesis).where(Thesis.id.in_(thesis_ids))).all()
        }
        if thesis_ids
        else {}
    )
    student_ids = {attempt.student_id for attempt in attempts.values()}
    students = people_repository.students_by_ids(session, list(student_ids))
    student_names = {
        student_id: (student.person.display_name if student is not None else "")
        for student_id, student in students.items()
    }
    call_ids = {row.call_id for row in appointments}
    calls = (
        {
            row.id: row
            for row in session.scalars(
                select(DefenceCall).where(DefenceCall.id.in_(call_ids))
            ).all()
        }
        if call_ids
        else {}
    )
    slot_ids = {row.slot_id for row in appointments}
    slots = (
        {
            row.id: row
            for row in session.scalars(
                select(DefenceSlot).where(DefenceSlot.id.in_(slot_ids))
            ).all()
        }
        if slot_ids
        else {}
    )
    room_ids = {row.room_id for row in appointments}
    rooms = (
        {row.id: row for row in session.scalars(select(Room).where(Room.id.in_(room_ids))).all()}
        if room_ids
        else {}
    )
    return attempts, theses, student_names, calls, slots, rooms


def _role_maps(
    session: Session,
    *,
    teacher_id: str,
    committee_ids: set[str],
    thesis_ids: set[str],
) -> tuple[dict[str, str], dict[str, str]]:
    committee_roles = (
        {
            row.committee_id: row.role
            for row in session.scalars(
                select(CommitteeMember).where(
                    CommitteeMember.teacher_id == teacher_id,
                    CommitteeMember.committee_id.in_(committee_ids),
                )
            ).all()
        }
        if committee_ids
        else {}
    )
    supervisor_roles: dict[str, str] = {}
    if thesis_ids:
        rows = session.scalars(
            select(ThesisSupervisor).where(
                ThesisSupervisor.teacher_id == teacher_id,
                ThesisSupervisor.thesis_id.in_(thesis_ids),
            )
        ).all()
        rank = {role: index for index, role in enumerate(SUPERVISOR_ROLE_PRIORITY)}
        for row in rows:
            current = supervisor_roles.get(row.thesis_id)
            if current is None or rank.get(row.role, 99) < rank.get(current, 99):
                supervisor_roles[row.thesis_id] = row.role
    return committee_roles, supervisor_roles


def role_contexts(
    session: Session,
    *,
    teacher_id: str,
    rows: list[DefenceAppointment],
    attempts: dict[str, ThesisAttempt],
) -> dict[str, tuple[DefenceCalendarRoleKind, str]]:
    """Return the teacher's role context per appointment."""

    committee_ids = {row.committee_id for row in rows}
    thesis_ids = {attempts[row.attempt_id].thesis_id for row in rows if row.attempt_id in attempts}
    committee_roles, supervisor_roles = _role_maps(
        session,
        teacher_id=teacher_id,
        committee_ids=committee_ids,
        thesis_ids=thesis_ids,
    )
    contexts: dict[str, tuple[DefenceCalendarRoleKind, str]] = {}
    for row in rows:
        role = committee_roles.get(row.committee_id)
        if role is not None:
            contexts[row.id] = (DefenceCalendarRoleKind.COMMITTEE, role)
            continue
        attempt = attempts.get(row.attempt_id)
        if attempt is None:
            continue
        supervision_role = supervisor_roles.get(attempt.thesis_id)
        if supervision_role is not None:
            contexts[row.id] = (
                DefenceCalendarRoleKind.SUPERVISION,
                supervision_role,
            )
    return contexts


def slot_interval_utc(
    slot: DefenceSlot,
    timezone: str,
) -> tuple[datetime, datetime]:
    zone = ZoneInfo(timezone)
    starts = datetime.combine(slot.slot_date, slot.start_time, tzinfo=zone).astimezone(UTC)
    ends = datetime.combine(slot.slot_date, slot.end_time, tzinfo=zone).astimezone(UTC)
    return starts, ends


def _window_start(now: datetime) -> datetime:
    now_utc = now.astimezone(UTC) if now.tzinfo is not None else now.replace(tzinfo=UTC)
    return now_utc - timedelta(days=AGENDA_WINDOW_DAYS)


def list_agenda_entries(
    session: Session,
    *,
    teacher_id: str,
    now: datetime,
    timezone: str,
) -> list[AgendaEntry]:
    """Return the teacher's confirmed duty appointments in the bounded window."""

    ids = set(
        session.scalars(
            select(DefenceAppointment.id)
            .join(
                CommitteeMember,
                CommitteeMember.committee_id == DefenceAppointment.committee_id,
            )
            .where(
                CommitteeMember.teacher_id == teacher_id,
                DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
            )
        ).all()
    )
    ids.update(
        session.scalars(
            select(DefenceAppointment.id)
            .join(
                ThesisAttempt,
                ThesisAttempt.id == DefenceAppointment.attempt_id,
            )
            .join(
                ThesisSupervisor,
                ThesisSupervisor.thesis_id == ThesisAttempt.thesis_id,
            )
            .where(
                ThesisSupervisor.teacher_id == teacher_id,
                DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
            )
        ).all()
    )
    if not ids:
        return []
    rows = list(
        session.scalars(
            select(DefenceAppointment).where(
                DefenceAppointment.id.in_(ids),
                DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
            )
        ).all()
    )
    attempts, theses, student_names, calls, slots, rooms = _load_appointment_context(session, rows)
    contexts = role_contexts(
        session,
        teacher_id=teacher_id,
        rows=rows,
        attempts=attempts,
    )
    now_utc = now.astimezone(UTC) if now.tzinfo is not None else now.replace(tzinfo=UTC)
    window_start = _window_start(now)
    entries: list[AgendaEntry] = []
    for row in rows:
        attempt = attempts.get(row.attempt_id)
        thesis = theses.get(attempt.thesis_id) if attempt is not None else None
        call = calls.get(row.call_id)
        slot = slots.get(row.slot_id)
        room = rooms.get(row.room_id)
        if attempt is None or thesis is None or call is None or slot is None or room is None:
            continue
        starts_at, ends_at = slot_interval_utc(slot, timezone)
        if ends_at < window_start:
            continue
        role_context = contexts.get(row.id)
        entries.append(
            AgendaEntry(
                appointment_id=row.id,
                attempt_id=attempt.id,
                thesis_id=thesis.id,
                thesis_title=thesis.title,
                student_name=student_names.get(attempt.student_id, ""),
                call_id=call.id,
                call_name=call.name,
                slot_id=slot.id,
                slot_date=slot.slot_date,
                start_time=slot.start_time,
                end_time=slot.end_time,
                room_id=room.id,
                room_code=room.code,
                room_name=room.name,
                committee_id=row.committee_id,
                state=DefenceAppointmentState(row.state),
                version=row.version,
                role_kind=role_context[0] if role_context is not None else None,
                role=role_context[1] if role_context is not None else None,
                starts_at_utc=starts_at,
                ends_at_utc=ends_at,
                is_past=ends_at <= now_utc,
            )
        )
    entries.sort(key=lambda entry: (entry.starts_at_utc, entry.appointment_id))
    return entries


def _role_label(role: str | None, locale: str) -> str | None:
    if role is None:
        return None
    labels = ROLE_LABELS.get(locale) or ROLE_LABELS["en"]
    return labels.get(role, role)


def _escape_text(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
    )


def _format_ics_datetime(value: datetime) -> str:
    return as_utc(value).strftime("%Y%m%dT%H%M%SZ")


def _fold_line(line: str) -> list[str]:
    folded: list[str] = []
    current = ""
    for character in line:
        candidate = current + character
        if len(candidate.encode("utf-8")) > 75 and current:
            folded.append(current)
            current = " " + character
        else:
            current = candidate
    folded.append(current)
    return folded


def _calendar_events(
    session: Session,
    *,
    teacher_id: str,
    now: datetime,
    timezone: str,
    public_base_url: str,
    locale: str,
) -> list[IcsEvent]:
    participant_rows = session.execute(
        select(DefenceCalendarParticipant, DefenceCalendarEvent)
        .join(
            DefenceCalendarEvent,
            DefenceCalendarEvent.id == DefenceCalendarParticipant.event_id,
        )
        .where(DefenceCalendarParticipant.teacher_id == teacher_id)
    ).all()
    if not participant_rows:
        return []
    attempt_ids = {event.attempt_id for _, event in participant_rows}
    latest_by_attempt = _latest_appointments_by_attempt(session, attempt_ids)
    appointment_ids = {
        participant.last_appointment_id
        for participant, _ in participant_rows
        if participant.last_appointment_id is not None
    }
    appointment_ids.update(
        appointment.id for appointment in latest_by_attempt.values() if appointment is not None
    )
    appointments_by_id = (
        {
            row.id: row
            for row in session.scalars(
                select(DefenceAppointment).where(DefenceAppointment.id.in_(appointment_ids))
            ).all()
        }
        if appointment_ids
        else {}
    )
    context_appointments = list(appointments_by_id.values()) or list(latest_by_attempt.values())
    attempts, theses, student_names, _calls, slots, rooms = _load_appointment_context(
        session, context_appointments
    )
    zone = ZoneInfo(timezone)
    window_start = _window_start(now)
    committee_ids = {row.committee_id for row in context_appointments}
    thesis_ids = {attempt.thesis_id for attempt in attempts.values()}
    committee_roles, supervisor_roles = _role_maps(
        session,
        teacher_id=teacher_id,
        committee_ids=committee_ids,
        thesis_ids=thesis_ids,
    )
    base = public_base_url.rstrip("/")
    events: list[IcsEvent] = []
    for participant, event in participant_rows:
        latest = latest_by_attempt.get(event.attempt_id)
        reference = (
            appointments_by_id.get(participant.last_appointment_id)
            if participant.last_appointment_id is not None
            else latest
        )
        if reference is None:
            reference = latest
        status: str
        sequence: int
        changed_at: datetime
        if participant.removed_at is not None:
            if as_utc(participant.removed_at) < window_start:
                continue
            status = "CANCELLED"
            sequence = participant.removed_revision or event.revision
            changed_at = as_utc(participant.removed_at)
        else:
            if latest is None:
                continue
            reference = latest
            if latest.state == DefenceAppointmentState.CONFIRMED.value:
                status = "CONFIRMED"
            elif latest.state == DefenceAppointmentState.CANCELLED.value:
                status = "CANCELLED"
            else:
                continue
            sequence = event.revision
            if latest.state == DefenceAppointmentState.CANCELLED.value:
                cancelled_at = latest.cancelled_at or event.last_modified_at
                if as_utc(cancelled_at) < window_start:
                    continue
                changed_at = as_utc(cancelled_at)
            else:
                reference = latest
                changed_at = as_utc(event.last_modified_at)
        # The active event must still fall in the agenda window; a removal
        # tombstone stays bounded by the removal time checked above.
        starts: datetime | None = None
        ends: datetime | None = None
        slot = slots.get(reference.slot_id) if reference is not None else None
        room = rooms.get(reference.room_id) if reference is not None else None
        if slot is not None:
            starts = datetime.combine(slot.slot_date, slot.start_time, tzinfo=zone).astimezone(UTC)
            ends = datetime.combine(slot.slot_date, slot.end_time, tzinfo=zone).astimezone(UTC)
        if participant.removed_at is None:
            if status == "CONFIRMED" and ends is not None and ends < window_start:
                continue
            if status == "CANCELLED" and changed_at < window_start:
                continue

        attempt = attempts.get(event.attempt_id)
        thesis = theses.get(attempt.thesis_id) if attempt is not None else None
        student_name = student_names.get(attempt.student_id, "") if attempt is not None else ""
        role: str | None = None
        if reference is not None:
            role = committee_roles.get(reference.committee_id)
            if role is None and attempt is not None:
                role = supervisor_roles.get(attempt.thesis_id)
        summary = thesis.title if thesis is not None else None
        location = room.name if room is not None else None
        description_lines: list[str] = []
        if summary is not None:
            description_lines.append(f"Thesis: {summary}")
        if student_name:
            description_lines.append(f"Student: {student_name}")
        role_label = _role_label(role, locale)
        if role_label is not None:
            description_lines.append(f"Role: {role_label}")
        if room is not None:
            description_lines.append(f"Room: {room.name}")
        description = "\n".join(description_lines) or None
        url = f"{base}/theses/{thesis.id}" if thesis is not None else f"{base}/my-defence"
        events.append(
            IcsEvent(
                uid=event.event_key,
                sequence=sequence,
                status=status,
                dtstamp=changed_at,
                dtstart=starts,
                dtend=ends,
                summary=summary,
                location=location,
                description=description,
                url=url,
            )
        )
    events.sort(
        key=lambda event: (
            event.dtstart or event.dtstamp,
            event.uid,
            event.status,
        )
    )
    return events


def build_calendar_ics(
    session: Session,
    *,
    teacher_id: str | None,
    now: datetime,
    timezone: str,
    public_base_url: str,
    locale: str = "en",
) -> str:
    events = (
        _calendar_events(
            session,
            teacher_id=teacher_id,
            now=now,
            timezone=timezone,
            public_base_url=public_base_url,
            locale="ca" if locale == "ca" else "en",
        )
        if teacher_id is not None
        else []
    )
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:{CALENDAR_PRODID}",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Agenda",
    ]
    for event in events:
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{event.uid}",
                f"DTSTAMP:{_format_ics_datetime(event.dtstamp)}",
                f"LAST-MODIFIED:{_format_ics_datetime(event.dtstamp)}",
                f"SEQUENCE:{event.sequence}",
                f"STATUS:{event.status}",
            ]
        )
        if event.dtstart is not None:
            lines.append(f"DTSTART:{_format_ics_datetime(event.dtstart)}")
        if event.dtend is not None:
            lines.append(f"DTEND:{_format_ics_datetime(event.dtend)}")
        if event.summary is not None:
            lines.append(f"SUMMARY:{_escape_text(event.summary)}")
        if event.location is not None:
            lines.append(f"LOCATION:{_escape_text(event.location)}")
        if event.description is not None:
            lines.append(f"DESCRIPTION:{_escape_text(event.description)}")
        if event.url is not None:
            lines.append(f"URL:{event.url}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    folded = [part for line in lines for part in _fold_line(line)]
    return "".join(f"{line}\r\n" for line in folded)


def etag_for_content(content: str) -> str:
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return f'"{digest}"'


def etag_matches(header: str | None, etag: str) -> bool:
    if not header:
        return False
    for raw in header.split(","):
        token = raw.strip()
        if token == "*" or token == etag or token == f"W/{etag}":
            return True
    return False
