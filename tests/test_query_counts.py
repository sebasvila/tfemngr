"""Regression tests that keep list endpoints free of per-row query fan-out."""

from __future__ import annotations

import json
from datetime import time, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.identity.roles import Role
from backend.modules.people.models import Person, Student, Teacher
from backend.modules.reference.models import (
    DefenceCall,
    DefenceSlot,
    DefenceSlotPattern,
    Degree,
    KnowledgeArea,
    Room,
    Term,
)
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.theses.models import (
    Thesis,
    ThesisAgreement,
    ThesisDegree,
    ThesisSupervisor,
    TopicRequest,
)
from backend.modules.theses.service import ThesisService
from backend.modules.topics.models import ThesisTopic, ThesisTopicDegree
from backend.platform.db import Database
from backend.shared.domain import (
    DefenceAppointmentSource,
    DefenceAppointmentState,
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    SchedulingRunScope,
    SchedulingRunStatus,
    SchedulingRunTrigger,
    ThesisDegreeKind,
    ThesisModality,
    ThesisStatus,
    ThesisSupervisorRole,
    ThesisTopicStatus,
)
from tests.support import count_selects, create_account
from tests.test_committees import _attempt as _committee_attempt
from tests.test_committees import _seed as _seed_committee_fixture
from tests.test_committees import _thesis as _committee_thesis

PASSWORD = "Query-Count-2026!Aa"


def login(client: TestClient, email: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": PASSWORD},
    )
    assert response.status_code == 200, response.text


def _teacher_topic(
    session: Session,
    *,
    teacher: Teacher,
    degree: Degree,
    area: KnowledgeArea,
    index: int,
) -> ThesisTopic:
    topic = ThesisTopic(
        owner_teacher_id=teacher.id,
        title=f"Topic {index}",
        abstract=f"Topic abstract {index}",
        modality=ThesisModality.A.value,
        main_area_id=area.id,
        status=ThesisTopicStatus.OPEN.value,
    )
    session.add(topic)
    session.flush()
    session.add(
        ThesisTopicDegree(
            topic_id=topic.id,
            degree_id=degree.id,
        )
    )
    return topic


def test_topic_list_query_count_does_not_grow_with_rows(
    app: FastAPI,
    database: Database,
) -> None:
    teacher_email = "query.topic.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.scalar(select(Teacher).where(Teacher.person.has(email=teacher_email)))
        assert teacher is not None
        degree = Degree(
            code="Q-TOPIC-DEG",
            name="Query topic degree",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(
            code="Q-TOPIC-AREA",
            name="Query topic area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([degree, area])
        session.flush()
        _teacher_topic(
            session,
            teacher=teacher,
            degree=degree,
            area=area,
            index=1,
        )

    with TestClient(app) as client:
        login(client, teacher_email)
        with count_selects(app.state.database) as one_row:
            response = client.get("/api/v1/topics", params={"limit": 100})
            assert response.status_code == 200, response.text

        with database.write_session() as session:
            teacher = session.scalar(select(Teacher).where(Teacher.person.has(email=teacher_email)))
            degree = session.scalar(select(Degree).where(Degree.code == "Q-TOPIC-DEG"))
            area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == "Q-TOPIC-AREA"))
            assert teacher is not None and degree is not None and area is not None
            for index in range(2, 26):
                _teacher_topic(
                    session,
                    teacher=teacher,
                    degree=degree,
                    area=area,
                    index=index,
                )

        with count_selects(app.state.database) as many_rows:
            response = client.get("/api/v1/topics", params={"limit": 100})
            assert response.status_code == 200, response.text
            assert len(response.json()["items"]) == 25

    assert len(many_rows) <= len(one_row) + 2


def test_thesis_overview_query_count_does_not_grow_with_rows(
    app: FastAPI,
    database: Database,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    vice_email = "query.thesis.vice@example.com"
    student_email = "query.thesis.student@example.com"
    create_account(
        database,
        email=vice_email,
        password=PASSWORD,
        roles=(Role.VICEDEAN,),
    )
    create_account(
        database,
        email=student_email,
        password=PASSWORD,
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        vice = session.scalar(select(Teacher).where(Teacher.person.has(email=vice_email)))
        student = session.scalar(select(Student).where(Student.person.has(email=student_email)))
        assert vice is not None and student is not None
        degree = Degree(
            code="Q-THESIS-DEG",
            name="Query thesis degree",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(
            code="Q-THESIS-AREA",
            name="Query thesis area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([degree, area])
        session.flush()
        student.degree_id = degree.id
        topic = ThesisTopic(
            owner_teacher_id=vice.id,
            title="Query thesis topic",
            abstract="Query thesis abstract.",
            modality=ThesisModality.A.value,
            main_area_id=area.id,
            status=ThesisTopicStatus.ASSIGNED.value,
        )
        session.add(topic)
        session.flush()
        _thesis(
            session,
            student=student,
            teacher=vice,
            topic=topic,
            degree=degree,
            index=1,
        )

    with TestClient(app) as client:
        login(client, vice_email)
        with count_selects(app.state.database) as one_row:
            response = client.get(
                "/api/v1/tfe-overview/theses",
                params={"scope": "ALL", "limit": 100},
            )
            assert response.status_code == 200, response.text

        with database.write_session() as session:
            vice = session.scalar(select(Teacher).where(Teacher.person.has(email=vice_email)))
            student = session.scalar(select(Student).where(Student.person.has(email=student_email)))
            topic = session.scalar(
                select(ThesisTopic).where(ThesisTopic.title == "Query thesis topic")
            )
            degree = session.scalar(select(Degree).where(Degree.code == "Q-THESIS-DEG"))
            assert (
                vice is not None
                and student is not None
                and topic is not None
                and degree is not None
            )
            for index in range(2, 26):
                _thesis(
                    session,
                    student=student,
                    teacher=vice,
                    topic=topic,
                    degree=degree,
                    index=index,
                )

        with count_selects(app.state.database) as many_rows:
            response = client.get(
                "/api/v1/tfe-overview/theses",
                params={"scope": "ALL", "limit": 100},
            )
            assert response.status_code == 200, response.text
            assert len(response.json()["items"]) == 25

        captured_context_rows: list[int] = []
        original_context = ThesisService._overview_context

        def capture_context(self, session, theses):
            captured_context_rows.append(len(theses))
            return original_context(self, session, theses)

        monkeypatch.setattr(ThesisService, "_overview_context", capture_context)
        filtered = client.get(
            "/api/v1/tfe-overview/theses",
            params={"scope": "ALL", "search": "Thesis 25", "limit": 1},
        )
        assert filtered.status_code == 200, filtered.text
        assert filtered.json()["total"] == 1
        assert len(filtered.json()["items"]) == 1
        assert captured_context_rows == [1]

    assert len(many_rows) <= len(one_row) + 2


def _thesis(
    session: Session,
    *,
    student: Student,
    teacher: Teacher,
    topic: ThesisTopic,
    degree: Degree,
    index: int,
) -> Thesis:
    thesis = Thesis(
        student_id=student.id,
        source_topic_id=topic.id,
        degree_id=degree.id,
        title=f"Thesis {index}",
        abstract=f"Thesis abstract {index}",
        modality=ThesisModality.A.value,
        main_area_id=topic.main_area_id,
        credits=12,
        status=ThesisStatus.DRAFT.value,
    )
    session.add(thesis)
    session.flush()
    session.add_all(
        [
            ThesisDegree(
                thesis_id=thesis.id,
                degree_id=degree.id,
                kind=ThesisDegreeKind.PRIMARY.value,
                code=degree.code,
                name=degree.name,
                level=degree.level,
                tfe_credits=12,
            ),
            ThesisSupervisor(
                thesis_id=thesis.id,
                role=ThesisSupervisorRole.ADVISOR.value,
                teacher_id=teacher.id,
            ),
            ThesisAgreement(thesis_id=thesis.id),
        ]
    )
    return thesis


def test_scheduling_appointment_query_counts_do_not_grow_with_rows(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, _headers, _ = superuser_client
    fixture = _seed_committee_fixture(database)
    call_id = fixture.current_call_id
    term_id = fixture.current_term_id
    with database.write_session() as session:
        call = session.get(DefenceCall, call_id)
        term = session.get(Term, term_id)
        degree = session.scalar(select(Degree).where(Degree.code == "COM-DEG"))
        area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == "COM-AREA"))
        teacher = session.get(Teacher, fixture.member_teacher_id)
        assert (
            call is not None
            and term is not None
            and degree is not None
            and area is not None
            and teacher is not None
        )
        room = Room(code="QC-SCHED-ROOM", name="Query count scheduling room")
        pattern = DefenceSlotPattern(
            call_id=call.id,
            start_time=time(9),
            end_time=time(10),
            slot_size_minutes=60,
        )
        session.add_all([room, pattern])
        session.flush()
        slots = [
            DefenceSlot(
                call_id=call.id,
                pattern_id=pattern.id,
                slot_date=call.defence_starts_on + timedelta(days=index),
                start_time=time(9),
                end_time=time(10),
            )
            for index in range(25)
        ]
        session.add_all(slots)
        session.flush()
        first = DefenceAppointment(
            attempt_id=fixture.attempt_id,
            committee_id=fixture.committee_id,
            call_id=call.id,
            slot_id=slots[0].id,
            room_id=room.id,
            state=DefenceAppointmentState.PROVISIONAL.value,
            source=DefenceAppointmentSource.SCHEDULING_RUN.value,
        )
        session.add(first)
        session.flush()
        first_appointment_id = first.id
        run = SchedulingRun(
            call_id=call.id,
            term_id=term.id,
            scope=SchedulingRunScope.CALL.value,
            trigger=SchedulingRunTrigger.MAIN.value,
            status=SchedulingRunStatus.COMPLETED.value,
            plan_snapshot_json=json.dumps([{"appointment_id": first.id}]),
        )
        session.add(run)
        session.flush()
        run_id = run.id

    with count_selects(app.state.database) as one_appointment:
        response = admin.get(
            f"/api/v1/defence-calls/{call_id}/appointments",
            params={"limit": 100},
        )
        assert response.status_code == 200, response.text
        assert response.json()["total"] == 1
    with count_selects(app.state.database) as one_run_appointment:
        response = admin.get(f"/api/v1/scheduling-runs/{run_id}")
        assert response.status_code == 200, response.text
        assert len(response.json()["appointments"]) == 1

    appointment_ids = [first_appointment_id]
    with database.write_session() as session:
        call = session.get(DefenceCall, call_id)
        term = session.get(Term, term_id)
        degree = session.scalar(select(Degree).where(Degree.code == "COM-DEG"))
        area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == "COM-AREA"))
        teacher = session.get(Teacher, fixture.member_teacher_id)
        room = session.scalar(select(Room).where(Room.code == "QC-SCHED-ROOM"))
        slots = list(
            session.scalars(
                select(DefenceSlot)
                .where(DefenceSlot.call_id == call_id)
                .order_by(DefenceSlot.slot_date, DefenceSlot.start_time)
            ).all()
        )
        assert (
            call is not None
            and term is not None
            and degree is not None
            and area is not None
            and teacher is not None
            and room is not None
        )
        for index in range(1, 25):
            person = Person(
                first_name="Query",
                last_name=f"Scheduling Student {index}",
                email=f"scheduling.query.student.{index}@example.com",
            )
            session.add(person)
            session.flush()
            student = Student(
                person_id=person.id,
                degree_id=degree.id,
                status=RecordStatus.ACTIVE.value,
            )
            session.add(student)
            session.flush()
            thesis = _committee_thesis(
                session,
                student=student,
                teacher=teacher,
                degree=degree,
                area=area,
                reference=f"QC-SCHED-{index}",
            )
            attempt = _committee_attempt(
                session,
                thesis=thesis,
                student=student,
                term=term,
                call=call,
                suffix=f"QC-SCHED-{index}",
            )
            appointment = DefenceAppointment(
                attempt_id=attempt.id,
                committee_id=fixture.committee_id,
                call_id=call.id,
                slot_id=slots[index].id,
                room_id=room.id,
                state=DefenceAppointmentState.PROVISIONAL.value,
                source=DefenceAppointmentSource.SCHEDULING_RUN.value,
            )
            session.add(appointment)
            session.flush()
            appointment_ids.append(appointment.id)
        run = session.get(SchedulingRun, run_id)
        assert run is not None
        run.plan_snapshot_json = json.dumps(
            [{"appointment_id": appointment_id} for appointment_id in appointment_ids]
        )

    with count_selects(app.state.database) as many_appointments:
        response = admin.get(
            f"/api/v1/defence-calls/{call_id}/appointments",
            params={"limit": 100},
        )
        assert response.status_code == 200, response.text
        assert response.json()["total"] == 25
        assert len(response.json()["items"]) == 25
    with count_selects(app.state.database) as many_run_appointments:
        response = admin.get(f"/api/v1/scheduling-runs/{run_id}")
        assert response.status_code == 200, response.text
        assert len(response.json()["appointments"]) == 25

    assert len(many_appointments) <= len(one_appointment) + 2
    assert len(many_run_appointments) <= len(one_run_appointment) + 2


def _pending_topic_request(
    session: Session,
    *,
    teacher: Teacher,
    degree: Degree,
    area: KnowledgeArea,
    index: int,
) -> TopicRequest:
    person = Person(
        first_name="Request",
        last_name=f"Student {index}",
        email=f"query.request.student.{index}@example.com",
    )
    session.add(person)
    session.flush()
    student = Student(
        person_id=person.id,
        degree_id=degree.id,
        status=RecordStatus.ACTIVE.value,
    )
    session.add(student)
    session.flush()
    topic = _teacher_topic(
        session,
        teacher=teacher,
        degree=degree,
        area=area,
        index=index,
    )
    request = TopicRequest(
        topic_id=topic.id,
        student_id=student.id,
        degree_id=degree.id,
    )
    session.add(request)
    session.flush()
    return request


def test_topic_request_inbox_query_count_does_not_grow_with_rows(
    app: FastAPI,
    database: Database,
) -> None:
    teacher_email = "query.requests.teacher@example.com"
    create_account(
        database,
        email=teacher_email,
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )
    with database.write_session() as session:
        teacher = session.scalar(select(Teacher).where(Teacher.person.has(email=teacher_email)))
        assert teacher is not None
        degree = Degree(
            code="Q-REQUEST-DEG",
            name="Query request degree",
            level=DegreeLevel.UNDERGRADUATE.value,
            kind=DegreeKind.SINGLE.value,
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(
            code="Q-REQUEST-AREA",
            name="Query request area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([degree, area])
        session.flush()
        _pending_topic_request(
            session,
            teacher=teacher,
            degree=degree,
            area=area,
            index=1,
        )

    with TestClient(app) as client:
        login(client, teacher_email)
        with count_selects(app.state.database) as one_row:
            response = client.get(
                "/api/v1/topic-requests",
                params={"workspace": "TEACHER", "status": "PENDING", "limit": 100},
            )
            assert response.status_code == 200, response.text
            assert response.json()["total"] == 1

        with database.write_session() as session:
            teacher = session.scalar(select(Teacher).where(Teacher.person.has(email=teacher_email)))
            degree = session.scalar(select(Degree).where(Degree.code == "Q-REQUEST-DEG"))
            area = session.scalar(
                select(KnowledgeArea).where(KnowledgeArea.code == "Q-REQUEST-AREA")
            )
            assert teacher is not None and degree is not None and area is not None
            for index in range(2, 26):
                _pending_topic_request(
                    session,
                    teacher=teacher,
                    degree=degree,
                    area=area,
                    index=index,
                )

        with count_selects(app.state.database) as many_rows:
            response = client.get(
                "/api/v1/topic-requests",
                params={"workspace": "TEACHER", "status": "PENDING", "limit": 100},
            )
            assert response.status_code == 200, response.text
            assert response.json()["total"] == 25
            assert len(response.json()["items"]) == 25

    assert len(many_rows) <= len(one_row) + 2


def test_query_count_header_is_opt_in(client) -> None:
    response = client.get("/health/ready", headers={"X-TFEM-Query-Count": "1"})
    assert response.status_code == 200, response.text
    assert int(response.headers["X-TFEM-Query-Count"]) >= 0
    plain = client.get("/health/ready")
    assert plain.status_code == 200, plain.text
    assert "X-TFEM-Query-Count" not in plain.headers
