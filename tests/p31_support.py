"""Shared P3.1 test world builders."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.enrolment.models import (
    EligibilityDecision,
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission, Role
from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    Degree,
    KnowledgeArea,
    Term,
)
from backend.modules.registrar.models import RegistrarEvent
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    DefenceCallKind,
    EligibilityResult,
    EligibilitySource,
    RecordStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTermOutcomeStatus,
    ThesisTopicStatus,
)
from backend.shared.time import utc_now
from tests.support import create_account

PASSWORD = "P31-Account-2026!Aa"


@dataclass
class P31World:
    degree_id: str
    area_id: str
    year_id: str
    term1_id: str
    term2_id: str
    ordinary_call_id: str
    additional_call_id: str
    term2_call_id: str
    teacher_id: str
    teacher_person_id: str
    student_ids: list[str]
    thesis_ids: list[str]
    extra_thesis_ids: list[str]
    student_emails: list[str]
    ordinary_deadline: datetime
    additional_deadline: datetime
    term2_deadline: datetime


def create_world(
    database: Database,
    *,
    prefix: str = "P31",
    students: int = 1,
    extra_theses: int = 0,
    additional_call: bool = True,
) -> P31World:
    now = utc_now()
    ordinary_deadline = now + timedelta(days=20)
    additional_deadline = now + timedelta(days=40)
    term2_deadline = now + timedelta(days=120)
    teacher_email = f"{prefix.lower()}.teacher@example.com"
    teacher_user_id = create_account(
        database,
        email=teacher_email,
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )
    student_emails = [f"{prefix.lower()}.student{i}@example.com" for i in range(students)]
    for email in student_emails:
        create_account(database, email=email, password=PASSWORD, roles=(Role.STUDENT,))
    with database.write_session() as session:
        teacher = session.scalar(select(Teacher).where(Teacher.person.has(email=teacher_email)))
        assert teacher is not None
        degree = Degree(
            code=f"{prefix}-DEG",
            name=f"{prefix} degree",
            level="UNDERGRADUATE",
            kind="SINGLE",
            tfe_credits=12,
            status=RecordStatus.ACTIVE.value,
        )
        area = KnowledgeArea(
            code=f"{prefix}-AREA",
            name=f"{prefix} area",
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([degree, area])
        session.flush()
        year = AcademicYear(
            code=f"{prefix}-YEAR",
            name=f"{prefix} year",
            starts_on=now.date() - timedelta(days=90),
            ends_on=now.date() + timedelta(days=500),
            status=RecordStatus.ACTIVE.value,
        )
        session.add(year)
        session.flush()
        term1 = Term(
            academic_year_id=year.id,
            code=f"{prefix}-T1",
            name=f"{prefix} term 1",
            sequence=1,
            starts_on=now.date() - timedelta(days=60),
            ends_on=now.date() + timedelta(days=90),
            inscription_deadline=now + timedelta(days=10),
            enrolment_opens_at=now - timedelta(days=20),
            enrolment_closes_at=now + timedelta(days=15),
            status=RecordStatus.ACTIVE.value,
        )
        term2 = Term(
            academic_year_id=year.id,
            code=f"{prefix}-T2",
            name=f"{prefix} term 2",
            sequence=2,
            starts_on=now.date() + timedelta(days=100),
            ends_on=now.date() + timedelta(days=260),
            inscription_deadline=now + timedelta(days=150),
            enrolment_opens_at=now + timedelta(days=90),
            enrolment_closes_at=now + timedelta(days=110),
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([term1, term2])
        session.flush()
        ordinary = DefenceCall(
            term_id=term1.id,
            code=f"{prefix}-ORD",
            name=f"{prefix} ordinary call",
            kind=DefenceCallKind.ORDINARY.value,
            submission_deadline=ordinary_deadline,
            enrolment_opens_at=now - timedelta(days=20),
            enrolment_closes_at=now + timedelta(days=15),
            defence_starts_on=now.date() + timedelta(days=30),
            defence_ends_on=now.date() + timedelta(days=45),
            status=RecordStatus.ACTIVE.value,
        )
        additional = DefenceCall(
            term_id=term1.id,
            code=f"{prefix}-ADD",
            name=f"{prefix} additional call",
            kind=DefenceCallKind.ADDITIONAL.value,
            submission_deadline=additional_deadline,
            enrolment_opens_at=now + timedelta(days=21),
            enrolment_closes_at=now + timedelta(days=35),
            defence_starts_on=now.date() + timedelta(days=50),
            defence_ends_on=now.date() + timedelta(days=65),
            status=(RecordStatus.ACTIVE.value if additional_call else RecordStatus.DISABLED.value),
        )
        term2_call = DefenceCall(
            term_id=term2.id,
            code=f"{prefix}-T2-ORD",
            name=f"{prefix} term 2 ordinary call",
            kind=DefenceCallKind.ORDINARY.value,
            submission_deadline=term2_deadline,
            enrolment_opens_at=now + timedelta(days=90),
            enrolment_closes_at=now + timedelta(days=110),
            defence_starts_on=now.date() + timedelta(days=130),
            defence_ends_on=now.date() + timedelta(days=145),
            status=RecordStatus.ACTIVE.value,
        )
        session.add_all([ordinary, additional, term2_call])
        session.flush()

        student_ids: list[str] = []
        thesis_ids: list[str] = []
        extra_thesis_ids: list[str] = []
        for index, email in enumerate(student_emails):
            student = session.scalar(select(Student).where(Student.person.has(email=email)))
            assert student is not None
            student.degree_id = degree.id
            student.registrar_user_id = f"{prefix}-REG-{index + 1}"
            thesis = _add_thesis(
                session,
                student=student,
                teacher=teacher,
                degree=degree,
                area=area,
                prefix=prefix,
                suffix=f"S{index + 1}",
                deadline=ordinary_deadline,
            )
            student_ids.append(student.id)
            thesis_ids.append(thesis.id)
            for extra_index in range(extra_theses):
                extra = _add_thesis(
                    session,
                    student=student,
                    teacher=teacher,
                    degree=degree,
                    area=area,
                    prefix=prefix,
                    suffix=f"S{index + 1}-X{extra_index + 1}",
                    deadline=ordinary_deadline,
                )
                extra_thesis_ids.append(extra.id)
        world = P31World(
            degree_id=degree.id,
            area_id=area.id,
            year_id=year.id,
            term1_id=term1.id,
            term2_id=term2.id,
            ordinary_call_id=ordinary.id,
            additional_call_id=additional.id,
            term2_call_id=term2_call.id,
            teacher_id=teacher.id,
            teacher_person_id=teacher.person_id,
            student_ids=student_ids,
            thesis_ids=thesis_ids,
            extra_thesis_ids=extra_thesis_ids,
            student_emails=student_emails,
            ordinary_deadline=ordinary_deadline,
            additional_deadline=additional_deadline,
            term2_deadline=term2_deadline,
        )
        del teacher_user_id
        return world


def _add_thesis(
    session: Session,
    *,
    student: Student,
    teacher: Teacher,
    degree: Degree,
    area: KnowledgeArea,
    prefix: str,
    suffix: str,
    deadline: datetime,
) -> Thesis:
    topic = ThesisTopic(
        owner_teacher_id=teacher.id,
        title=f"{prefix} thesis {suffix}",
        abstract="P3.1 test thesis abstract.",
        modality="A",
        main_area_id=area.id,
        status=ThesisTopicStatus.ASSIGNED.value,
    )
    session.add(topic)
    session.flush()
    thesis = Thesis(
        student_id=student.id,
        source_topic_id=topic.id,
        degree_id=degree.id,
        title=topic.title,
        abstract=topic.abstract,
        modality="A",
        main_area_id=area.id,
        credits=12,
        registrar_reference=f"{prefix}-THESIS-{suffix}",
        status=ThesisStatus.INSCRIBED.value,
    )
    session.add(thesis)
    session.flush()
    session.add(
        ThesisDegree(
            thesis_id=thesis.id,
            degree_id=degree.id,
            kind=ThesisDegreeKind.PRIMARY.value,
            code=degree.code,
            name=degree.name,
            level=degree.level,
            tfe_credits=12,
        )
    )
    session.add(
        EligibilityDecision(
            thesis_id=thesis.id,
            student_id=student.id,
            result=EligibilityResult.ELIGIBLE.value,
            source=EligibilitySource.REGISTRAR_RESULT.value,
            external_reference=f"{prefix}-ELIG-{suffix}",
            decided_at=deadline - timedelta(days=30),
            student_visible=True,
        )
    )
    return thesis


def add_attempt(
    session: Session,
    world: P31World,
    *,
    thesis_id: str,
    student_id: str,
    term_id: str,
    call_id: str,
    status: ThesisAttemptStatus = ThesisAttemptStatus.ENROLLED,
    source: ThesisAttemptEnrolmentSource = ThesisAttemptEnrolmentSource.ORDINARY,
    external_reference: str,
    additional_call_eligible_at: datetime | None = None,
    at: datetime | None = None,
    enrolment: TermEnrolment | None = None,
    create_outcome: bool = True,
) -> tuple[ThesisAttempt, TermEnrolment]:
    timestamp = at or utc_now()
    event = RegistrarEvent(
        task_id=None,
        thesis_id=thesis_id,
        student_id=student_id,
        event_type=RegistrarEventType.ENROLMENT_CONFIRMED.value,
        status=RegistrarEventStatus.APPLIED.value,
        external_reference=external_reference,
        academic_year_id=world.year_id,
        notes=None,
        dedupe_key=f"p31-attempt:{external_reference}",
        applied_at=timestamp,
    )
    session.add(event)
    session.flush()
    if enrolment is None:
        enrolment = session.scalar(
            select(TermEnrolment)
            .where(
                TermEnrolment.student_id == student_id,
                TermEnrolment.thesis_id == thesis_id,
                TermEnrolment.term_id == term_id,
            )
            .order_by(TermEnrolment.created_at.desc(), TermEnrolment.id.desc())
            .limit(1)
        )
    if enrolment is None:
        active = status in {
            ThesisAttemptStatus.ENROLLED,
            ThesisAttemptStatus.UNDER_REVIEW,
            ThesisAttemptStatus.APPROVED_FOR_DEFENCE,
            ThesisAttemptStatus.DEFENDED,
        }
        if active:
            conflicting = session.scalar(
                select(TermEnrolment).where(
                    TermEnrolment.student_id == student_id,
                    TermEnrolment.status == TermEnrolmentStatus.ACTIVE.value,
                )
            )
            if conflicting is not None:
                raise AssertionError("Test helper would violate one active term enrolment.")
        enrolment = TermEnrolment(
            student_id=student_id,
            thesis_id=thesis_id,
            term_id=term_id,
            status=(
                TermEnrolmentStatus.ACTIVE.value
                if active
                else {
                    ThesisAttemptStatus.EXPIRED: TermEnrolmentStatus.EXPIRED.value,
                    ThesisAttemptStatus.CLOSED: TermEnrolmentStatus.CLOSED.value,
                    ThesisAttemptStatus.CANCELLED: TermEnrolmentStatus.CANCELLED.value,
                }.get(status, TermEnrolmentStatus.ACTIVE.value)
            ),
            terminal_at=None if active else timestamp,
            terminal_reason=None if active else "P31_TEST_FIXTURE",
        )
        session.add(enrolment)
        session.flush()
    attempt = ThesisAttempt(
        term_enrolment_id=enrolment.id,
        thesis_id=thesis_id,
        student_id=student_id,
        term_id=term_id,
        call_id=call_id,
        status=status.value,
        enrolment_source=source.value,
        enrolment_confirmed_at=timestamp,
        registrar_event_id=event.id,
        additional_call_eligible_at=additional_call_eligible_at,
    )
    if status == ThesisAttemptStatus.EXPIRED:
        attempt.expired_at = timestamp
    if status == ThesisAttemptStatus.CANCELLED:
        attempt.cancelled_at = timestamp
    session.add(attempt)
    session.flush()
    if create_outcome:
        outcome = session.scalar(
            select(ThesisTermOutcome).where(
                ThesisTermOutcome.thesis_id == thesis_id,
                ThesisTermOutcome.term_id == term_id,
            )
        )
        if outcome is None:
            session.add(
                ThesisTermOutcome(
                    thesis_id=thesis_id,
                    term_id=term_id,
                    term_enrolment_id=enrolment.id,
                    status=ThesisTermOutcomeStatus.PENDING.value,
                    source_attempt_id=attempt.id,
                )
            )
            session.flush()
    return attempt, enrolment


def vice_actor(user_id: str = "p31-vice-user") -> Actor:
    return Actor(
        user=SimpleNamespace(id=user_id),  # type: ignore[arg-type]
        session=SimpleNamespace(),  # type: ignore[arg-type]
        roles=frozenset({Role.VICEDEAN}),
        permissions=frozenset({Permission.SUBMISSION_EXCEPTIONAL_APPROVAL}),
    )


def context(request_id: str = "p31-req") -> RequestContext:
    return RequestContext(request_id=request_id, ip_address="127.0.0.1")


def exceptional_record(attempt_id: str, record_id: str = "exception-1") -> Any:
    return SimpleNamespace(id=record_id, attempt_id=attempt_id)
