"""P3.4 dossier, access grants, and sensitive access-log tests."""

from __future__ import annotations

import json
from datetime import time, timedelta

import pytest
from fastapi import FastAPI
from sqlalchemy import func, select, text
from sqlalchemy.exc import DatabaseError

from backend.modules.audit.models import AuditEvent
from backend.modules.committees.models import Committee, CommitteeMember, CommitteeRun
from backend.modules.dossier.models import SubmissionAccessGrant, SubmissionAccessLog
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.models import User
from backend.modules.identity.roles import Role
from backend.modules.notifications.models import OutboxEvent
from backend.modules.people.models import Person, Teacher
from backend.modules.reference.models import DefenceSlot, DefenceSlotPattern, Room
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.submissions.models import Submission, SubmissionVersion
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
    SubmissionAccessKind,
)
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD
from tests.p32_support import PDF_BYTES, csrf, logged_in_client
from tests.p33_support import (
    approval_payload,
    attempt_version,
    create_review_world,
    make_clerk_admin,
    make_plain_clerk,
    make_teacher,
    make_vice,
    prepare_review_ready,
)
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
) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for role in (
        CommitteeMemberRole.PRESIDENT,
        CommitteeMemberRole.FIRST_VOCAL,
        CommitteeMemberRole.SECOND_VOCAL,
    ):
        email = f"{prefix.lower()}.{role.value.lower()}@example.com"
        create_account(database, email=email, password=PASSWORD, roles=(Role.TEACHER,))
        teacher_id, _user_id = teacher_identity(database, email)
        result.append(
            {
                "email": email,
                "password": PASSWORD,
                "teacher_id": teacher_id,
                "role": role.value,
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
) -> tuple[str, str, str]:
    with database.write_session() as session:
        room = session.scalar(select(Room).where(Room.code == "P34-ROOM"))
        if room is None:
            room = Room(
                code="P34-ROOM",
                name="Room 34",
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


def access_log_count(database: Database) -> int:
    with database.read_session() as session:
        return int(session.scalar(select(func.count()).select_from(SubmissionAccessLog)) or 0)


def test_approval_creates_grants_dossier_and_access_log(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P34A")
    committee_teachers = make_committee_teachers(database, "p34a")
    committee_id = add_committee(
        database,
        attempt_id=world.attempt_id,
        term_id=world.submission.world.term1_id,
        call_id=world.ordinary_call_id,
        members=[
            (item["teacher_id"], CommitteeMemberRole(item["role"])) for item in committee_teachers
        ],
    )
    version = prepare_review_ready(app, world, database)
    version_id = version["id"]
    approve_normally(app, database, world, version_id)

    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        submission = session.scalar(
            select(Submission).where(Submission.attempt_id == world.attempt_id)
        )
        assert submission is not None
        stored_version = session.get(SubmissionVersion, version_id)
        assert stored_version is not None
        assert stored_version.approved_at is not None
        grants = list(
            session.scalars(
                select(SubmissionAccessGrant)
                .where(SubmissionAccessGrant.submission_version_id == version_id)
                .order_by(SubmissionAccessGrant.teacher_id)
            ).all()
        )
        assert len(grants) == 3
        assert all(grant.revoked_at is None for grant in grants)
        assert {grant.source_committee_id for grant in grants} == {committee_id}
        assert {grant.teacher_id for grant in grants} == {
            item["teacher_id"] for item in committee_teachers
        }
        assert all(grant.granted_by_user_id is not None for grant in grants)
        assert {grant.granted_at for grant in grants} == {stored_version.approved_at}
        created_audits = list(
            session.scalars(
                select(AuditEvent).where(AuditEvent.action == "submission.access_grant.created")
            ).all()
        )
        assert len(created_audits) == 3
        assert all('"reason": "APPROVAL"' in (row.after_json or "") for row in created_audits)
        outbox = list(session.scalars(select(OutboxEvent)).all())
        payloads = [
            (event.dedupe_key, event.payload_json)
            for event in outbox
            if event.dedupe_key.startswith("submission-")
        ]
        assert sum(1 for key, _ in payloads if key.startswith("submission-submitted:")) == 1
        assert sum(1 for key, _ in payloads if key.startswith("submission-approved:")) == 1
        dossier_keys = [
            key for key, _ in payloads if key.startswith("submission-dossier-available:")
        ]
        assert len(dossier_keys) == 3
        assert all(committee_id in key for key in dossier_keys)

    # Dossier before scheduling.
    first = committee_teachers[0]
    with logged_in_client(app, first["email"], first["password"]) as client:
        response = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert response.status_code == 200, response.text
        assert response.headers["cache-control"] == "no-store"
        dossier = response.json()
        assert dossier["attempt_id"] == world.attempt_id
        assert dossier["thesis_title"]
        assert dossier["student_display_name"]
        assert dossier["primary_degree_code"] == "P34A-DEG"
        assert dossier["degree_level"] == "UNDERGRADUATE"
        assert dossier["credits"] == 12
        assert dossier["call_id"] == world.ordinary_call_id
        assert dossier["term_id"] == world.submission.world.term1_id
        assert dossier["submission_id"] == submission.id
        assert dossier["version"]["id"] == version_id
        assert dossier["version"]["status"] == "ACTIVE"
        assert dossier["version"]["approved_at"] is not None
        assert len(dossier["version"]["files"]) == 1
        dossier_file = dossier["version"]["files"][0]
        assert dossier_file["file_kind"] == "MANUSCRIPT"
        assert dossier_file["original_filename"] == "manuscript.pdf"
        assert dossier_file["display_filename"] == (
            "p34a-student0-user_p34a-thesis-s1_p34a-ord_v1.pdf"
        )
        assert dossier_file["sha256"]
        assert dossier["private_notice"]["content"] == "Private committee note"
        assert dossier["private_notice"]["frozen_at"] is not None
        assert [member["role"] for member in dossier["committee"]["members"]] == [
            "PRESIDENT",
            "FIRST_VOCAL",
            "SECOND_VOCAL",
        ]
        assert dossier["appointment"] is None
        assert "checks" not in dossier
        assert "evaluation" not in dossier
        assert "storage_key" not in response.text

        missing_aux = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier/files/AUXILIARY")
        assert missing_aux.status_code == 404, missing_aux.text
        assert missing_aux.json()["code"] == "NOT_FOUND"

        download = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier/files/MANUSCRIPT")
        assert download.status_code == 200, download.text
        assert download.content == PDF_BYTES
        assert (
            'attachment; filename="p34a-student0-user_p34a-thesis-s1_p34a-ord_v1.pdf"'
            in download.headers["content-disposition"]
        )
        assert "manuscript.pdf" not in download.headers["content-disposition"]
        assert download.headers["x-content-type-options"] == "nosniff"
        assert "no-store" in download.headers["cache-control"]

        unknown_appointment = client.get("/api/v1/defence-appointments/missing/dossier")
        assert unknown_appointment.status_code == 404
        assert unknown_appointment.json()["code"] == "NOT_FOUND"

    # Add a provisional appointment and read via the appointment alias.
    appointment_id, _slot_id, _room_id = add_appointment(
        database,
        attempt_id=world.attempt_id,
        committee_id=committee_id,
        call_id=world.ordinary_call_id,
    )
    with logged_in_client(app, first["email"], first["password"]) as client:
        alias = client.get(f"/api/v1/defence-appointments/{appointment_id}/dossier")
        assert alias.status_code == 200, alias.text
        assert alias.json()["appointment"]["id"] == appointment_id
        assert alias.json()["appointment"]["state"] == "PROVISIONAL"
        alias_download = client.get(
            f"/api/v1/defence-appointments/{appointment_id}/dossier/files/MANUSCRIPT"
        )
        assert alias_download.status_code == 200
        assert alias_download.content == PDF_BYTES

    with database.write_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
        assert appointment is not None
        appointment.state = DefenceAppointmentState.CONFIRMED.value
        appointment.confirmed_at = utc_now()
        session.flush()
    with logged_in_client(app, first["email"], first["password"]) as client:
        refreshed = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert refreshed.status_code == 200
        assert refreshed.json()["appointment"]["state"] == "CONFIRMED"
        assert refreshed.json()["appointment"]["confirmed_at"] is not None

    with database.read_session() as session:
        logs = list(
            session.scalars(
                select(SubmissionAccessLog)
                .where(SubmissionAccessLog.submission_version_id == version_id)
                .order_by(SubmissionAccessLog.occurred_at, SubmissionAccessLog.id)
            ).all()
        )
        kinds = [row.access_kind for row in logs]
        assert kinds.count(SubmissionAccessKind.DOSSIER_VIEW.value) == 3
        assert kinds.count(SubmissionAccessKind.DOSSIER_FILE_DOWNLOAD.value) == 2
        grant = session.scalar(
            select(SubmissionAccessGrant).where(
                SubmissionAccessGrant.submission_version_id == version_id,
                SubmissionAccessGrant.teacher_id == first["teacher_id"],
            )
        )
        assert grant is not None
        download_log = next(
            row
            for row in logs
            if row.access_kind == SubmissionAccessKind.DOSSIER_FILE_DOWNLOAD.value
        )
        assert download_log.access_grant_id == grant.id
        assert download_log.file_object_id is not None
        assert download_log.role_scope == "current_committee"
        assert download_log.version_status == "ACTIVE"
        assert download_log.actor_user_id is not None
        assert download_log.request_id is not None or download_log.ip_address is not None

    # Authorization denials create no new access-log rows.
    baseline = access_log_count(database)
    make_clerk_admin(database)
    make_plain_clerk(database)
    make_vice(database)
    make_teacher(database, email="p34a.other@example.com")
    make_teacher(database, email="p34a.coordinator@example.com")
    from backend.modules.identity.roles import Role as RoleValue

    with database.write_session() as session:
        user = session.scalar(
            select(User)
            .join(Person, Person.id == User.person_id)
            .where(Person.email == "p34a.coordinator@example.com")
        )
        assert user is not None
    # Add degree coordinator role to an account.
    create_account(
        database,
        email="p34a.degreecoord@example.com",
        password=PASSWORD,
        roles=(RoleValue.TEACHER, RoleValue.DEGREE_COORDINATOR),
    )
    for email, password in (
        (world.student_email, world.student_password),
        (world.teacher_email, world.teacher_password),
        ("p33.clerkadmin@example.com", PASSWORD),
        ("p33.clerk@example.com", PASSWORD),
        ("p34a.other@example.com", PASSWORD),
        ("p34a.degreecoord@example.com", PASSWORD),
    ):
        with logged_in_client(app, email, password) as client:
            denied = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
            assert denied.status_code == 403, (email, denied.text)
            denied_download = client.get(
                f"/api/v1/attempts/{world.attempt_id}/dossier/files/MANUSCRIPT"
            )
            assert denied_download.status_code == 403, (email, denied_download.text)
    assert access_log_count(database) == baseline

    second = committee_teachers[1]
    with logged_in_client(app, second["email"], second["password"]) as client:
        allowed = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert allowed.status_code == 200, allowed.text
    assert access_log_count(database) == baseline + 1

    # Revoked grants no longer authorize access even while committee membership stays.
    with database.write_session() as session:
        grant_row = session.scalar(
            select(SubmissionAccessGrant).where(
                SubmissionAccessGrant.submission_version_id == version_id,
                SubmissionAccessGrant.teacher_id == first["teacher_id"],
            )
        )
        assert grant_row is not None
        grant_row.revoked_at = utc_now()
        grant_row.revocation_reason = "COMMITTEE_REPLACEMENT"
        grant_row.revoked_by_user_id = grant_row.granted_by_user_id
        session.flush()
    with logged_in_client(app, first["email"], first["password"]) as client:
        revoked = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert revoked.status_code == 403, revoked.text
    assert access_log_count(database) == baseline + 1


def test_access_log_reader_permissions_filters_and_immutability(
    app: FastAPI,
    database: Database,
    superuser_client,
) -> None:
    world = create_review_world(database, prefix="P34B")
    committee_teachers = make_committee_teachers(database, "p34b")
    add_committee(
        database,
        attempt_id=world.attempt_id,
        term_id=world.submission.world.term1_id,
        call_id=world.ordinary_call_id,
        members=[
            (item["teacher_id"], CommitteeMemberRole(item["role"])) for item in committee_teachers
        ],
    )
    version = prepare_review_ready(app, world, database)
    version_id = version["id"]
    approve_normally(app, database, world, version_id)
    first = committee_teachers[0]
    with logged_in_client(app, first["email"], first["password"]) as client:
        assert client.get(f"/api/v1/attempts/{world.attempt_id}/dossier").status_code == 200
        assert (
            client.get(f"/api/v1/attempts/{world.attempt_id}/dossier/files/MANUSCRIPT").status_code
            == 200
        )

    make_clerk_admin(database)
    make_plain_clerk(database)
    make_vice(database)
    make_teacher(database, email="p34b.other@example.com")
    superuser, _headers, _secret = superuser_client

    url = f"/api/v1/submission-versions/{version_id}/access-log"
    with logged_in_client(app, "p33.clerkadmin@example.com", PASSWORD) as clerk_admin:
        response = clerk_admin.get(url)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["total"] == 3
        assert body["limit"] == 25
        assert body["offset"] == 0
        assert [item["access_kind"] for item in body["items"]] == [
            "DOSSIER_FILE_DOWNLOAD",
            "DOSSIER_VIEW",
            "REVIEW_VIEW",
        ]
        assert body["items"][0]["file_kind"] == "MANUSCRIPT"
        assert body["items"][0]["original_filename"] == "manuscript.pdf"
        assert body["items"][0]["display_filename"] == (
            "p34b-student0-user_p34b-thesis-s1_p34b-ord_v1.pdf"
        )
        assert body["items"][0]["actor_display_name"]
        assert body["items"][1]["file_object_id"] is None
        assert body["items"][2]["role_scope"] == "current_approver"
        assert "storage_key" not in response.text
        assert "Private committee note" not in response.text

        filtered = clerk_admin.get(url, params={"access_kind": "DOSSIER_VIEW"})
        assert filtered.status_code == 200
        assert filtered.json()["total"] == 1
        assert filtered.json()["items"][0]["access_kind"] == "DOSSIER_VIEW"

        by_scope = clerk_admin.get(url, params={"role_scope": "vicdean_exceptional"})
        assert by_scope.status_code == 200
        assert by_scope.json()["total"] == 0

        page = clerk_admin.get(url, params={"limit": 1, "offset": 2})
        assert page.status_code == 200
        assert page.json()["total"] == 3
        assert len(page.json()["items"]) == 1
        assert page.json()["items"][0]["access_kind"] == "REVIEW_VIEW"

        assert clerk_admin.get(url, params={"limit": 0}).status_code == 422
        assert clerk_admin.get(url, params={"limit": 101}).status_code == 422
        assert clerk_admin.get(url, params={"offset": -1}).status_code == 422

    from tests.p33_support import upload_submission_version

    second_world = create_review_world(database, prefix="P34B2")
    second_version = upload_submission_version(app, second_world)
    with logged_in_client(app, "p33.vice@example.com", PASSWORD) as vice:
        assert vice.get(url).status_code == 200
        context = vice.get(f"/api/v1/submission-versions/{second_version['id']}/exceptional-review")
        assert context.status_code == 200, context.text
        exceptional = vice.get(
            f"/api/v1/submission-versions/{second_version['id']}/access-log",
            params={"access_kind": "EXCEPTIONAL_REVIEW_VIEW"},
        )
        assert exceptional.status_code == 200
        assert exceptional.json()["total"] == 1
        assert exceptional.json()["items"][0]["role_scope"] == "vicdean_exceptional"

    assert superuser.get(url).status_code == 200

    for email, password in (
        ("p33.clerk@example.com", PASSWORD),
        ("p34b.other@example.com", PASSWORD),
        (world.student_email, world.student_password),
    ):
        with logged_in_client(app, email, password) as client:
            denied = client.get(url)
            assert denied.status_code == 403, (email, denied.text)

    with database.read_session() as session:
        log_row = session.scalar(select(SubmissionAccessLog).limit(1))
        assert log_row is not None
        log_id = log_row.id
        read_audits = int(
            session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(AuditEvent.action == "submission.access_log.viewed")
            )
            or 0
        )
        assert read_audits >= 4
    with pytest.raises(DatabaseError), database.write_engine.begin() as connection:
        connection.execute(
            text("UPDATE submission_access_log SET ip_address = :ip WHERE id = :id"),
            {"ip": "192.0.2.1", "id": log_id},
        )
    with pytest.raises(DatabaseError), database.write_engine.begin() as connection:
        connection.execute(
            text("DELETE FROM submission_access_log WHERE id = :id"),
            {"id": log_id},
        )
    with database.read_session() as session:
        assert session.get(SubmissionAccessLog, log_id) is not None


def test_dossier_before_approval_and_after_membership_removal(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P34C")
    committee_teachers = make_committee_teachers(database, "p34c")
    add_committee(
        database,
        attempt_id=world.attempt_id,
        term_id=world.submission.world.term1_id,
        call_id=world.ordinary_call_id,
        members=[
            (item["teacher_id"], CommitteeMemberRole(item["role"])) for item in committee_teachers
        ],
    )
    version = prepare_review_ready(app, world, database)
    version_id = version["id"]
    baseline = access_log_count(database)
    first = committee_teachers[0]
    with logged_in_client(app, first["email"], first["password"]) as client:
        before = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert before.status_code == 404, before.text
        assert before.json()["code"] == "SUBMISSION_DOSSIER_NOT_AVAILABLE"
        assert (
            client.get(f"/api/v1/attempts/{world.attempt_id}/dossier/files/MANUSCRIPT").status_code
            == 404
        )

    approve_normally(app, database, world, version_id)
    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, world.attempt_id)
        assert attempt is not None
        committee = session.scalar(
            select(Committee).where(
                Committee.attempt_id == world.attempt_id,
                Committee.status == CommitteeStatus.ACTIVE.value,
            )
        )
        assert committee is not None
        member = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee.id,
                CommitteeMember.teacher_id == first["teacher_id"],
            )
        )
        assert member is not None
        session.delete(member)
        session.flush()
    with logged_in_client(app, first["email"], first["password"]) as client:
        denied = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert denied.status_code == 403, denied.text
    assert access_log_count(database) == baseline


def link_teacher_scope(
    database: Database,
    teacher_id: str,
    *,
    degree_id: str,
    area_id: str,
) -> None:
    from backend.modules.people.models import TeacherArea, TeacherDegree

    with database.write_session() as session:
        session.add(TeacherDegree(teacher_id=teacher_id, degree_id=degree_id))
        session.add(TeacherArea(teacher_id=teacher_id, area_id=area_id))
        session.flush()


def test_committee_replacement_revokes_and_grants_dossier_access(
    app: FastAPI,
    database: Database,
) -> None:
    world = create_review_world(database, prefix="P34D")
    committee_teachers = make_committee_teachers(database, "p34d")
    for item in committee_teachers:
        link_teacher_scope(
            database,
            item["teacher_id"],
            degree_id=world.degree_id,
            area_id=world.submission.world.area_id,
        )
    committee_id = add_committee(
        database,
        attempt_id=world.attempt_id,
        term_id=world.submission.world.term1_id,
        call_id=world.ordinary_call_id,
        members=[
            (item["teacher_id"], CommitteeMemberRole(item["role"])) for item in committee_teachers
        ],
    )
    version = prepare_review_ready(app, world, database)
    version_id = version["id"]
    approve_normally(app, database, world, version_id)
    before_events = len(
        [
            key
            for key in _outbox_dedupe_keys(database)
            if key.startswith("submission-dossier-available:")
        ]
    )
    assert before_events == 3

    candidate_email = "p34d.candidate@example.com"
    create_account(database, email=candidate_email, password=PASSWORD, roles=(Role.TEACHER,))
    candidate_teacher_id, _ = teacher_identity(database, candidate_email)
    from backend.modules.reference.models import KnowledgeArea

    with database.write_session() as session:
        other_area = KnowledgeArea(
            code="P34D-OTHER-AREA",
            name="Other area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add(other_area)
        session.flush()
        other_area_id = other_area.id
    link_teacher_scope(
        database,
        candidate_teacher_id,
        degree_id=world.degree_id,
        area_id=other_area_id,
    )
    make_clerk_admin(database)
    with database.read_session() as session:
        replaced_member = session.scalar(
            select(CommitteeMember).where(
                CommitteeMember.committee_id == committee_id,
                CommitteeMember.role == CommitteeMemberRole.SECOND_VOCAL.value,
            )
        )
        assert replaced_member is not None
        replaced_member_id = replaced_member.id
        replaced_teacher_id = replaced_member.teacher_id

    with logged_in_client(app, "p33.clerkadmin@example.com", PASSWORD) as clerk:
        response = clerk.post(
            f"/api/v1/committees/{committee_id}/replacements",
            headers=csrf(clerk),
            json={
                "scope": "SINGLE_MEMBER",
                "replaced_committee_member_id": replaced_member_id,
                "requested_teacher_id": candidate_teacher_id,
                "reason": "Second vocal must be replaced.",
            },
        )
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["status"] == "COMPLETED", body
        replacement_id = body["id"]
        new_committee_id = body["new_committee_id"]
        assert new_committee_id is not None

    with database.read_session() as session:
        grants = list(
            session.scalars(
                select(SubmissionAccessGrant).where(
                    SubmissionAccessGrant.submission_version_id == version_id
                )
            ).all()
        )
        by_teacher = {}
        for grant in grants:
            by_teacher.setdefault(grant.teacher_id, []).append(grant)
        assert len(by_teacher) == 4
        replaced_grants = by_teacher[replaced_teacher_id]
        assert len(replaced_grants) == 1
        assert replaced_grants[0].revoked_at is not None
        assert replaced_grants[0].revocation_reason == "COMMITTEE_REPLACEMENT"
        assert replaced_grants[0].version == 2
        for item in committee_teachers:
            if item["teacher_id"] == replaced_teacher_id:
                continue
            active = [grant for grant in by_teacher[item["teacher_id"]] if grant.revoked_at is None]
            assert len(active) == 1
            assert active[0].source_committee_id == committee_id
            assert active[0].version == 1
        new_grants = by_teacher[candidate_teacher_id]
        assert len(new_grants) == 1
        assert new_grants[0].revoked_at is None
        assert new_grants[0].source_committee_id == new_committee_id
        revoked_audits = list(
            session.scalars(
                select(AuditEvent).where(AuditEvent.action == "submission.access_grant.revoked")
            ).all()
        )
        assert len(revoked_audits) == 1
        after = json.loads(revoked_audits[0].after_json or "{}")
        assert after["replacement_id"] == replacement_id
        assert after["old_committee_id"] == committee_id
        assert after["new_committee_id"] == new_committee_id
        assert after["teacher_id"] == replaced_teacher_id
        created_after = list(
            session.scalars(
                select(AuditEvent).where(
                    AuditEvent.action == "submission.access_grant.created",
                    AuditEvent.after_json.like(f'%"{replacement_id}"%'),
                )
            ).all()
        )
        assert len(created_after) == 1
        assert '"COMMITTEE_REPLACEMENT"' in (created_after[0].after_json or "")

    after_events = len(
        [
            key
            for key in _outbox_dedupe_keys(database)
            if key.startswith("submission-dossier-available:")
        ]
    )
    assert after_events == before_events

    removed = next(item for item in committee_teachers if item["teacher_id"] == replaced_teacher_id)
    with logged_in_client(app, removed["email"], removed["password"]) as client:
        denied = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert denied.status_code == 403, denied.text
    with logged_in_client(app, candidate_email, PASSWORD) as client:
        allowed = client.get(f"/api/v1/attempts/{world.attempt_id}/dossier")
        assert allowed.status_code == 200, allowed.text
        assert allowed.json()["committee"]["id"] == new_committee_id


def _outbox_dedupe_keys(database: Database) -> list[str]:
    with database.read_session() as session:
        return list(session.scalars(select(OutboxEvent.dedupe_key)).all())


def test_p32_file_download_records_student_and_approver_access(
    app: FastAPI,
    database: Database,
) -> None:
    from tests.p32_support import ZIP_BYTES, upload_version

    world = create_review_world(database, prefix="P34E")
    with logged_in_client(app, world.student_email, world.student_password) as student:
        uploaded = upload_version(
            student,
            world.attempt_id,
            auxiliary=("annex.zip", ZIP_BYTES, "application/zip"),
            idempotency_key="p34-file-access-1",
        )
        assert uploaded.status_code == 201, uploaded.text
        version_id = uploaded.json()["version"]["id"]
        files = {item["file_kind"]: item for item in uploaded.json()["version"]["files"]}
        assert set(files) == {"MANUSCRIPT", "AUXILIARY"}
        student_download = student.get(f"/api/v1/submission-versions/{version_id}/files/MANUSCRIPT")
        assert student_download.status_code == 200, student_download.text
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        teacher_download = teacher.get(f"/api/v1/submission-versions/{version_id}/files/AUXILIARY")
        assert teacher_download.status_code == 200, teacher_download.text
        assert teacher_download.content == ZIP_BYTES

    with database.read_session() as session:
        logs = list(
            session.scalars(
                select(SubmissionAccessLog)
                .where(SubmissionAccessLog.submission_version_id == version_id)
                .order_by(SubmissionAccessLog.occurred_at, SubmissionAccessLog.id)
            ).all()
        )
        assert len(logs) == 2
        assert [row.access_kind for row in logs] == ["FILE_DOWNLOAD", "FILE_DOWNLOAD"]
        assert [row.role_scope for row in logs] == ["student_owner", "current_approver"]
        assert all(row.access_grant_id is None for row in logs)
        assert logs[0].file_object_id == files["MANUSCRIPT"]["id"]
        assert logs[1].file_object_id == files["AUXILIARY"]["id"]
        assert all(row.version_status == "ACTIVE" for row in logs)
        assert all(row.actor_user_id is not None for row in logs)
