"""Shared P3.4 dossier, grant, and notification test helpers."""

from __future__ import annotations

from datetime import time, timedelta

from fastapi import FastAPI
from sqlalchemy import select

from backend.modules.committees.models import Committee, CommitteeMember, CommitteeRun
from backend.modules.identity.models import User
from backend.modules.identity.roles import Role
from backend.modules.people.models import Person, Teacher
from backend.modules.reference.models import DefenceSlot, DefenceSlotPattern, Room
from backend.modules.scheduling.models import DefenceAppointment
from backend.platform.db import Database
from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    CommitteeStatus,
    DefenceAppointmentSource,
    DefenceAppointmentState,
    RecordStatus,
)
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD
from tests.p32_support import csrf, logged_in_client
from tests.p33_support import approval_payload, attempt_version
from tests.support import create_account


def teacher_identity(database: Database, email: str) -> tuple[str, str]:
    with database.read_session() as session:
        row = session.execute(
            select(Teacher.id, User.id)
            .join(Person, Person.id == Teacher.person_id)
            .join(User, User.person_id == Person.id)
            .where(Person.email == email)
        ).first()
        assert row is not None
        return str(row[0]), str(row[1])


def add_committee(
    database: Database,
    *,
    attempt_id: str,
    term_id: str,
    call_id: str,
    members: list[tuple[str, CommitteeMemberRole]],
    status: str = CommitteeStatus.ACTIVE.value,
) -> str:
    now = utc_now()
    with database.write_session() as session:
        run = CommitteeRun(
            call_id=call_id,
            term_id=term_id,
            scope=CommitteeRunScope.SINGLE_ATTEMPT.value,
            trigger=CommitteeRunTrigger.MAIN.value,
            status=CommitteeRunStatus.COMPLETED.value,
            started_at=now,
            completed_at=now,
            created_at=now,
            updated_at=now,
        )
        session.add(run)
        session.flush()
        committee = Committee(
            run_id=run.id,
            attempt_id=attempt_id,
            term_id=term_id,
            call_id=call_id,
            status=status,
            created_at=now,
            updated_at=now,
        )
        session.add(committee)
        session.flush()
        for teacher_id, role in members:
            session.add(
                CommitteeMember(
                    committee_id=committee.id,
                    teacher_id=teacher_id,
                    role=role.value,
                    created_at=now,
                    updated_at=now,
                )
            )
        session.flush()
        return committee.id


def make_committee_teachers(
    database: Database,
    prefix: str,
    *,
    roles: tuple[Role, ...] = (Role.TEACHER,),
) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for member_role in (
        CommitteeMemberRole.PRESIDENT,
        CommitteeMemberRole.FIRST_VOCAL,
        CommitteeMemberRole.SECOND_VOCAL,
    ):
        email = f"{prefix.lower()}.{member_role.value.lower()}@example.com"
        create_account(database, email=email, password=PASSWORD, roles=roles)
        teacher_id, _user_id = teacher_identity(database, email)
        result.append(
            {
                "email": email,
                "password": PASSWORD,
                "teacher_id": teacher_id,
                "role": member_role.value,
            }
        )
    return result


def approve_normally(app: FastAPI, database: Database, world, version_id: str) -> None:
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        response = teacher.post(
            f"/api/v1/submission-versions/{version_id}/approve",
            headers=csrf(teacher),
            json=approval_payload(attempt_version(database, world.attempt_id)),
        )
        assert response.status_code == 200, response.text


def add_appointment(
    database: Database,
    *,
    attempt_id: str,
    committee_id: str,
    call_id: str,
    state: str = DefenceAppointmentState.PROVISIONAL.value,
    room_code: str = "P34-ROOM",
    room_name: str = "Room 34",
) -> tuple[str, str, str]:
    with database.write_session() as session:
        room = session.scalar(select(Room).where(Room.code == room_code))
        if room is None:
            room = Room(
                code=room_code,
                name=room_name,
                concurrent_defences=1,
                status=RecordStatus.ACTIVE.value,
            )
            session.add(room)
            session.flush()
        pattern = session.scalar(
            select(DefenceSlotPattern).where(DefenceSlotPattern.call_id == call_id)
        )
        if pattern is None:
            pattern = DefenceSlotPattern(
                call_id=call_id,
                start_time=time(9, 0),
                end_time=time(12, 0),
                slot_size_minutes=60,
            )
            session.add(pattern)
            session.flush()
        slot_date = utc_now().date() + timedelta(days=35)
        slot = session.scalar(
            select(DefenceSlot).where(
                DefenceSlot.call_id == call_id,
                DefenceSlot.slot_date == slot_date,
                DefenceSlot.start_time == time(9, 0),
            )
        )
        if slot is None:
            slot = DefenceSlot(
                call_id=call_id,
                pattern_id=pattern.id,
                slot_date=slot_date,
                start_time=time(9, 0),
                end_time=time(10, 0),
            )
            session.add(slot)
            session.flush()
        appointment = DefenceAppointment(
            attempt_id=attempt_id,
            committee_id=committee_id,
            call_id=call_id,
            slot_id=slot.id,
            room_id=room.id,
            state=state,
            source=DefenceAppointmentSource.SCHEDULING_RUN.value,
            confirmed_at=utc_now() if state == DefenceAppointmentState.CONFIRMED.value else None,
        )
        session.add(appointment)
        session.flush()
        return appointment.id, slot.id, room.id
