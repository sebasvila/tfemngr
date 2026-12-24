"""Teacher TFE duty agenda, calendar revisions, and authenticated ICS export."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.committees.models import CommitteeMember
from backend.modules.enrolment.lifecycle import cancel_active_appointments
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.models import User
from backend.modules.people.models import Person, Student, Teacher
from backend.modules.reference.models import DefenceSlot
from backend.modules.scheduling.calendar import slot_interval_utc
from backend.modules.scheduling.models import (
    DefenceAppointment,
    DefenceCalendarEvent,
    DefenceCalendarParticipant,
)
from backend.modules.scheduling.service import SchedulingService
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI
from backend.shared.domain import DefenceAppointmentState, RecordStatus
from backend.shared.time import as_utc, utc_now
from tests.test_committees import (
    MEMBER_EMAIL,
    STUDENT_EMAIL,
    UNRELATED_TEACHER_EMAIL,
    _client,
    _seed,
)
from tests.test_scheduling import (
    SCHEDULING_TEST_NOW,
    SchedulingFixture,
    _add_scheduling_resources,
    _appointment_version,
    _committee_member_id,
    _create_appointment,
)

UTC_NOW = SCHEDULING_TEST_NOW.astimezone(UTC)


@pytest.fixture
def bare_committee_fixture(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
):
    del superuser_client
    return _seed(database)


@pytest.fixture
def scheduling_fixture(
    database: Database,
    bare_committee_fixture,
) -> SchedulingFixture:
    return _add_scheduling_resources(database, bare_committee_fixture)


@pytest.fixture(autouse=True)
def fixed_agenda_now(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(SchedulingService, "_now", lambda _self: SCHEDULING_TEST_NOW)


def _confirm_appointment(
    database: Database,
    fixture: SchedulingFixture,
    admin: TestClient,
    headers: dict[str, str],
    *,
    slot_index: int = 0,
    room_index: int = 0,
) -> str:
    appointment_id = _create_appointment(
        database,
        fixture,
        state=DefenceAppointmentState.PROVISIONAL,
        slot_index=slot_index,
        room_index=room_index,
    )
    response = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/confirm",
        headers=headers,
        json={"version": 1},
    )
    assert response.status_code == 200, response.text
    return appointment_id


def test_agenda_exposes_teacher_roles_and_excludes_student_own_defence(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _confirm_appointment(database, scheduling_fixture, admin, headers)

    with _client(app, MEMBER_EMAIL) as member:
        response = member.get("/api/v1/me/defence-agenda")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["total"] == 1
        item = body["items"][0]
        assert item["id"] == appointment_id
        assert item["attempt_id"] == scheduling_fixture.committee.attempt_id
        assert item["role_kind"] == "COMMITTEE"
        assert item["role"] == "PRESIDENT"
        assert item["is_past"] is False

        existing = member.get("/api/v1/me/defence-appointments")
        assert existing.status_code == 200, existing.text
        assert existing.json()["items"][0]["role_kind"] == "COMMITTEE"
        assert existing.json()["items"][0]["role"] == "PRESIDENT"

    with _client(app, UNRELATED_TEACHER_EMAIL) as unrelated:
        assert unrelated.get("/api/v1/me/defence-agenda").json()["total"] == 0
        with database.write_session() as session:
            attempt = session.get(ThesisAttempt, scheduling_fixture.committee.attempt_id)
            teacher = session.scalar(
                select(Teacher).where(Teacher.person.has(email=UNRELATED_TEACHER_EMAIL))
            )
            assert attempt is not None and teacher is not None
            session.add(
                ThesisSupervisor(
                    thesis_id=attempt.thesis_id,
                    teacher_id=teacher.id,
                    role="CO_ADVISOR",
                )
            )
        supervisor_body = unrelated.get("/api/v1/me/defence-agenda").json()
        assert supervisor_body["total"] == 1
        assert supervisor_body["items"][0]["role_kind"] == "SUPERVISION"
        assert supervisor_body["items"][0]["role"] == "CO_ADVISOR"

    with _client(app, STUDENT_EMAIL) as student:
        # The teacher-only agenda is empty for a student; the legacy personal
        # schedule endpoint still returns the student's own confirmed defence.
        assert student.get("/api/v1/me/defence-agenda").json()["total"] == 0
        assert student.get("/api/v1/me/defence-appointments").json()["total"] == 1

        # A dual teacher+student profile is teacher duty only; the user's own
        # student defence is excluded from both reads.
        with database.write_session() as session:
            student_row = session.scalar(
                select(Student).where(Student.person.has(email=STUDENT_EMAIL))
            )
            assert student_row is not None
            session.add(
                Teacher(
                    person_id=student_row.person_id,
                    full_time=True,
                    status=RecordStatus.ACTIVE.value,
                )
            )
        assert student.get("/api/v1/me/defence-agenda").json()["total"] == 0
        assert student.get("/api/v1/me/defence-appointments").json()["total"] == 0


def test_agenda_hides_provisional_appointment(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    del superuser_client
    _create_appointment(
        database,
        scheduling_fixture,
        state=DefenceAppointmentState.PROVISIONAL,
    )
    with _client(app, MEMBER_EMAIL) as member:
        assert member.get("/api/v1/me/defence-agenda").json()["total"] == 0
        assert "BEGIN:VEVENT" not in member.get("/api/v1/me/defence-agenda.ics").text


def test_agenda_window_marks_past_and_excludes_older_than_30_days(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _confirm_appointment(
        database,
        scheduling_fixture,
        admin,
        headers,
        slot_index=0,
    )
    with database.write_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        slot = appointment.slot_id
        from backend.modules.reference.models import DefenceSlot

        slot_row = session.get(DefenceSlot, slot)
        assert slot_row is not None
        slot_row.slot_date = SCHEDULING_TEST_NOW.date() - timedelta(days=20)

    with _client(app, MEMBER_EMAIL) as member:
        body = member.get("/api/v1/me/defence-agenda").json()
        assert body["total"] == 1
        assert body["items"][0]["is_past"] is True

    with database.write_session() as session:
        slot_row = session.get(DefenceSlot, slot)
        assert slot_row is not None
        slot_row.slot_date = SCHEDULING_TEST_NOW.date() - timedelta(days=31)
    with _client(app, MEMBER_EMAIL) as member:
        assert member.get("/api/v1/me/defence-agenda").json()["total"] == 0


def test_ics_export_is_authenticated_deterministic_and_folded(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    with database.write_session() as session:
        thesis = session.get(Thesis, scheduling_fixture.committee.thesis_id)
        assert thesis is not None
        thesis.title = (
            "Sistemes fiables, telemetria; seguretat \\\\ i "
            "una descripció prou llarga per forçar el plegat de línies UTF-8"
        )
        attempt = session.get(ThesisAttempt, scheduling_fixture.committee.attempt_id)
        assert attempt is not None
        student = session.get(Student, attempt.student_id)
        assert student is not None
        person = session.get(Person, student.person_id)
        assert person is not None
        person.first_name = "Núria"
        person.last_name = "Puig, Jr.; Àrea"

    appointment_id = _confirm_appointment(database, scheduling_fixture, admin, headers)
    attempt_id = scheduling_fixture.committee.attempt_id
    uid = f"defence-{attempt_id}@tfemngr"
    path = "/api/v1/me/defence-agenda.ics"

    with _client(app, MEMBER_EMAIL) as member:
        first = member.get(path)
        assert first.status_code == 200, first.text
        assert first.headers["content-type"].startswith("text/calendar")
        assert "tfe-duty-agenda.ics" in first.headers["content-disposition"]
        etag = first.headers["etag"]
        assert etag.startswith('"') and etag.endswith('"')
        content = first.text
        assert content.endswith("END:VCALENDAR\r\n")
        assert "\n" not in content.replace("\r\n", "")
        lines = content.split("\r\n")
        assert all(len(line.encode("utf-8")) <= 75 for line in lines)
        assert any(line.startswith(" ") for line in lines)
        assert f"UID:{uid}\r\n" in content
        assert "SEQUENCE:1\r\n" in content
        assert "STATUS:CONFIRMED\r\n" in content
        unfolded = content.replace("\r\n ", "")
        assert "DESCRIPTION:" in unfolded
        assert "Student: Núria Puig\\, Jr.\\; Àrea" in unfolded
        assert "Role: President" in unfolded
        assert "Committee thesis abstract." not in unfolded
        assert "Scheduling room A" in unfolded
        thesis_url = f"URL:http://localhost:8080/theses/{scheduling_fixture.committee.thesis_id}"
        assert thesis_url in content
        assert content.count("BEGIN:VEVENT") == 1

        second = member.get(path)
        assert second.status_code == 200
        assert second.text == content
        assert second.headers["etag"] == etag

        not_modified = member.get(path, headers={"If-None-Match": etag})
        assert not_modified.status_code == 304
        assert not_modified.content == b""
        assert not_modified.headers["etag"] == etag

        changed = member.get(path, headers={"If-None-Match": '"different"'})
        assert changed.status_code == 200

    with _client(app, STUDENT_EMAIL) as student:
        calendar = student.get(path)
        assert calendar.status_code == 200
        assert "BEGIN:VEVENT" not in calendar.text

    with TestClient(app) as anonymous:
        assert anonymous.get(path).status_code == 401
        assert anonymous.get("/api/v1/me/defence-agenda").status_code == 401

    # Revisions are persisted on the event row.
    with database.read_session() as session:
        event = session.scalar(
            select(DefenceCalendarEvent).where(DefenceCalendarEvent.attempt_id == attempt_id)
        )
        assert event is not None
        assert event.event_key == uid
        assert event.revision == 1
        participants = list(
            session.scalars(
                select(DefenceCalendarParticipant).where(
                    DefenceCalendarParticipant.event_id == event.id
                )
            ).all()
        )
        assert participants
        assert all(participant.removed_at is None for participant in participants)
    assert appointment_id


def test_reschedule_advances_sequence_without_changing_uid(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _confirm_appointment(database, scheduling_fixture, admin, headers)
    path = "/api/v1/me/defence-agenda.ics"
    uid = f"defence-{scheduling_fixture.committee.attempt_id}@tfemngr"
    with _client(app, MEMBER_EMAIL) as member:
        before = member.get(path).text
        assert f"UID:{uid}\r\n" in before
        assert "SEQUENCE:1\r\n" in before
        assert "DTSTART:" in before

    rescheduled = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/reschedule",
        headers=headers,
        json={
            "version": _appointment_version(database, appointment_id),
            "slot_id": scheduling_fixture.slot_ids[1],
            "reason": "Moved to the next slot.",
        },
    )
    assert rescheduled.status_code == 200, rescheduled.text

    with _client(app, MEMBER_EMAIL) as member:
        after = member.get(path)
        assert after.status_code == 200
        assert after.text.count("BEGIN:VEVENT") == 1
        assert f"UID:{uid}\r\n" in after.text
        assert "SEQUENCE:2\r\n" in after.text
        assert after.text != before
        agenda = member.get("/api/v1/me/defence-agenda").json()
        assert agenda["total"] == 1
        assert agenda["items"][0]["slot_id"] == scheduling_fixture.slot_ids[1]


def test_cancel_emits_bounded_cancelled_tombstone(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _confirm_appointment(database, scheduling_fixture, admin, headers)
    path = "/api/v1/me/defence-agenda.ics"
    uid = f"defence-{scheduling_fixture.committee.attempt_id}@tfemngr"

    cancelled = admin.post(
        f"/api/v1/defence-appointments/{appointment_id}/cancel",
        headers=headers,
        json={
            "version": _appointment_version(database, appointment_id),
            "reason": "No room available.",
        },
    )
    assert cancelled.status_code == 200, cancelled.text
    with _client(app, MEMBER_EMAIL) as member:
        body = member.get(path).text
        assert f"UID:{uid}\r\n" in body
        assert "SEQUENCE:2\r\n" in body
        assert "STATUS:CANCELLED\r\n" in body
        assert "STATUS:CONFIRMED" not in body
        assert member.get("/api/v1/me/defence-agenda").json()["total"] == 0

    with database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None and appointment.cancelled_at is not None
        cancelled_at = as_utc(appointment.cancelled_at)
        event = session.scalar(
            select(DefenceCalendarEvent).where(
                DefenceCalendarEvent.attempt_id == scheduling_fixture.committee.attempt_id
            )
        )
        assert event is not None and event.revision == 2

    later = cancelled_at.astimezone(ZoneInfo("Europe/Andorra")) + timedelta(days=31)
    monkeypatch.setattr(SchedulingService, "_now", lambda _self: later)
    with _client(app, MEMBER_EMAIL) as member:
        expired = member.get(path).text
        assert "BEGIN:VEVENT" not in expired
        assert "BEGIN:VCALENDAR" in expired


def test_deadline_expiry_records_calendar_revision(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    _confirm_appointment(database, scheduling_fixture, admin, headers)
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, scheduling_fixture.committee.attempt_id)
        assert attempt is not None
        cancelled_ids = cancel_active_appointments(
            session,
            attempt,
            now=UTC_NOW,
            reason="SUBMISSION_DEADLINE_EXPIRED",
        )
        assert len(cancelled_ids) == 1
        event = session.scalar(
            select(DefenceCalendarEvent).where(DefenceCalendarEvent.attempt_id == attempt.id)
        )
        assert event is not None
        assert event.revision == 2
    with _client(app, MEMBER_EMAIL) as member:
        body = member.get("/api/v1/me/defence-agenda.ics").text
        assert "STATUS:CANCELLED\r\n" in body
        assert "SEQUENCE:2\r\n" in body


def test_committee_replacement_tombstones_removed_teacher_and_activates_new_member(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _confirm_appointment(database, scheduling_fixture, admin, headers)
    replacement_member_id = _committee_member_id(database, scheduling_fixture)
    with database.read_session() as session:
        replaced = session.get(CommitteeMember, replacement_member_id)
        assert replaced is not None
        old_teacher_id = replaced.teacher_id
        old_teacher_email = session.scalar(
            select(Person.email)
            .join(Teacher, Teacher.person_id == Person.id)
            .where(Teacher.id == old_teacher_id)
        )
        assert old_teacher_email

    response = admin.post(
        f"/api/v1/committees/{scheduling_fixture.committee.committee_id}/replacements",
        headers=headers,
        json={
            "scope": "SINGLE_MEMBER",
            "replaced_committee_member_id": replacement_member_id,
            "reason": "Replacement after committee issue.",
        },
    )
    assert response.status_code == 201, response.text
    replacement = response.json()
    assert replacement["status"] == "COMPLETED", replacement
    assert replacement["old_appointment_id"] == appointment_id
    new_appointment_id = replacement["new_appointment_id"]
    assert new_appointment_id is not None
    new_member = next(
        member
        for member in replacement["new_committee"]["members"]
        if member["role"] == "SECOND_VOCAL"
    )
    new_teacher_id = new_member["teacher_id"]
    with database.read_session() as session:
        new_teacher_email = session.scalar(
            select(Person.email)
            .join(Teacher, Teacher.person_id == Person.id)
            .where(Teacher.id == new_teacher_id)
        )
        assert new_teacher_email
        event = session.scalar(
            select(DefenceCalendarEvent).where(
                DefenceCalendarEvent.attempt_id == scheduling_fixture.committee.attempt_id
            )
        )
        assert event is not None and event.revision == 2

    uid = f"defence-{scheduling_fixture.committee.attempt_id}@tfemngr"
    with _client(app, old_teacher_email) as old_teacher:
        old_calendar = old_teacher.get("/api/v1/me/defence-agenda.ics")
        assert old_calendar.status_code == 200
        assert f"UID:{uid}\r\n" in old_calendar.text
        assert "STATUS:CANCELLED\r\n" in old_calendar.text
        assert "SEQUENCE:2\r\n" in old_calendar.text
        assert old_teacher.get("/api/v1/me/defence-agenda").json()["total"] == 0

    with _client(app, new_teacher_email) as new_member_client:
        new_calendar = new_member_client.get("/api/v1/me/defence-agenda.ics")
        assert new_calendar.status_code == 200
        assert f"UID:{uid}\r\n" in new_calendar.text
        assert "STATUS:CONFIRMED\r\n" in new_calendar.text
        assert "SEQUENCE:2\r\n" in new_calendar.text
        new_agenda = new_member_client.get("/api/v1/me/defence-agenda").json()
        assert new_agenda["total"] == 1
        assert new_agenda["items"][0]["role_kind"] == "COMMITTEE"
        assert new_agenda["items"][0]["role"] == "SECOND_VOCAL"


def test_agenda_deduplicates_teacher_with_multiple_relationships(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    _confirm_appointment(database, scheduling_fixture, admin, headers)
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, scheduling_fixture.committee.attempt_id)
        teacher = session.scalar(select(Teacher).where(Teacher.person.has(email=MEMBER_EMAIL)))
        assert attempt is not None and teacher is not None
        session.add(
            ThesisSupervisor(
                thesis_id=attempt.thesis_id,
                teacher_id=teacher.id,
                role="ADVISOR",
            )
        )

    with _client(app, MEMBER_EMAIL) as member:
        body = member.get("/api/v1/me/defence-agenda").json()
        assert body["total"] == 1
        assert body["items"][0]["role_kind"] == "COMMITTEE"
        assert body["items"][0]["role"] == "PRESIDENT"
        calendar = member.get("/api/v1/me/defence-agenda.ics").text
        assert calendar.count("BEGIN:VEVENT") == 1


def test_disabled_account_is_rejected_from_agenda_and_export(
    app: FastAPI,
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    _confirm_appointment(database, scheduling_fixture, admin, headers)
    with _client(app, MEMBER_EMAIL) as member:
        assert member.get("/api/v1/me/defence-agenda.ics").status_code == 200
        with database.write_session() as session:
            user = session.scalar(select(User).where(User.login_id == MEMBER_EMAIL.split("@")[0]))
            assert user is not None
            user.access_expires_at = utc_now() - timedelta(minutes=1)
        assert member.get("/api/v1/me/defence-agenda.ics").status_code == 401
        assert member.get("/api/v1/me/defence-agenda").status_code == 401


def test_0047_migration_backfills_calendar_event_and_downgrades(
    database: Database,
    scheduling_fixture: SchedulingFixture,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    appointment_id = _confirm_appointment(database, scheduling_fixture, admin, headers)
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database.database_url)
    command.downgrade(config, "0046_text_length_categories")
    with database.read_session() as session:
        assert session.get(DefenceAppointment, appointment_id) is not None
    command.upgrade(config, "head")
    with database.read_session() as session:
        event = session.scalar(
            select(DefenceCalendarEvent).where(
                DefenceCalendarEvent.attempt_id == scheduling_fixture.committee.attempt_id
            )
        )
        assert event is not None
        assert event.revision == 1
        assert event.event_key == (f"defence-{scheduling_fixture.committee.attempt_id}@tfemngr")
        participants = list(
            session.scalars(
                select(DefenceCalendarParticipant).where(
                    DefenceCalendarParticipant.event_id == event.id
                )
            ).all()
        )
        assert participants


def test_school_timezone_dst_slot_conversion() -> None:
    winter = DefenceSlot(
        id="winter",
        call_id="call",
        pattern_id="pattern",
        slot_date=date(2026, 1, 15),
        start_time=time(9, 0),
        end_time=time(10, 0),
    )
    summer = DefenceSlot(
        id="summer",
        call_id="call",
        pattern_id="pattern",
        slot_date=date(2026, 7, 15),
        start_time=time(9, 0),
        end_time=time(10, 0),
    )
    assert slot_interval_utc(winter, "Europe/Andorra") == (
        datetime(2026, 1, 15, 8, 0, tzinfo=UTC),
        datetime(2026, 1, 15, 9, 0, tzinfo=UTC),
    )
    assert slot_interval_utc(summer, "Europe/Andorra") == (
        datetime(2026, 7, 15, 7, 0, tzinfo=UTC),
        datetime(2026, 7, 15, 8, 0, tzinfo=UTC),
    )
