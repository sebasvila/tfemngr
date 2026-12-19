"""Deterministic peak-call scenarios for the committee load benchmark.

The shape follows the architecture's 320-theses-per-year ceiling: 224 targets
in one term, 60 active full-time teachers across eight knowledge areas, two
degree levels, a tenth of the pool on reduced availability, and two teachers
removed from the call by a zero capacity factor. The pure-request builder and
the database builder describe the same population so planning cost can be read
from either without changing the workload.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import func, select

from backend.modules.committees.planner import (
    CommitteePlanRequest,
    CommitteeTarget,
    PlannerTeacher,
)
from backend.modules.enrolment.models import TermEnrolment, ThesisAttempt
from backend.modules.people.models import (
    Person,
    Student,
    Teacher,
    TeacherArea,
    TeacherAvailabilityExclusion,
    TeacherDegree,
)
from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    Degree,
    KnowledgeArea,
    Term,
)
from backend.modules.registrar.models import (
    RegistrarEvent,
    RegistrarTask,
)
from backend.modules.theses.models import Thesis, ThesisDegree, ThesisSupervisor
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    DefenceCallKind,
    RecordStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    TeacherAvailabilityReason,
    TeacherAvailabilityStatus,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTopicStatus,
)
from backend.shared.time import utc_now

PEAK_TARGETS = 224
PEAK_TEACHERS = 60
AREA_COUNT = 8
ZERO_AVAILABILITY = (7, 55)
REDUCED_AVAILABILITY = (12, 24, 36, 48)
PART_TIME = (3, 41)


@dataclass(frozen=True)
class PeakCall:
    """Identifiers of a seeded peak call."""

    term_id: str
    call_id: str
    degree_ids: tuple[str, str]
    teacher_count: int
    target_count: int


def _teacher_shape(index: int) -> tuple[tuple[int, ...], tuple[int, ...], bool, str]:
    areas = [index % AREA_COUNT]
    if index % 3 == 0:
        areas.append((index + 3) % AREA_COUNT)
    degrees = [0] if index % 2 == 0 else [0, 1]
    full_time = index not in PART_TIME
    if index in ZERO_AVAILABILITY:
        factor = "0"
    elif index in REDUCED_AVAILABILITY:
        factor = "0.5"
    else:
        factor = "1"
    return tuple(areas), tuple(degrees), full_time, factor


def peak_plan_request() -> CommitteePlanRequest:
    """Return the pure-planner request for the peak scenario."""

    teachers = []
    for index in range(PEAK_TEACHERS):
        areas, degrees, full_time, factor = _teacher_shape(index)
        teachers.append(
            PlannerTeacher(
                teacher_id=f"teacher-{index:03d}",
                full_time=full_time,
                area_ids=frozenset(f"area-{area}" for area in areas),
                degree_ids=frozenset(f"degree-{degree}" for degree in degrees),
                availability_factor=Decimal(factor),
                service_count=index % 7,
                capacity_units=Decimal("2") * Decimal(factor),
                last_served_at=(datetime(2025, 3, 1, tzinfo=UTC) if index % 4 == 0 else None),
            )
        )

    targets = []
    for index in range(PEAK_TARGETS):
        main = index % AREA_COUNT
        level = "UNDERGRADUATE" if index % 2 == 0 else "MASTER"
        degree = 0 if index % 2 == 0 else 1
        targets.append(
            CommitteeTarget(
                attempt_id=f"attempt-{index:04d}",
                thesis_id=f"thesis-{index:04d}",
                term_id="term-peak",
                call_id="call-peak",
                degree_level=level,
                degree_ids=frozenset({f"degree-{degree}"}),
                area_ids=frozenset({f"area-{main}", f"area-{(main + 2) % AREA_COUNT}"}),
                main_area_id=f"area-{main}",
                supervisor_teacher_ids=frozenset({f"teacher-{(index * 7) % PEAK_TEACHERS:03d}"}),
            )
        )

    return CommitteePlanRequest(
        policy_version="committee-policy-v1",
        targets=tuple(targets),
        teachers=tuple(teachers),
    )


def _peak_term(session) -> tuple[Term, DefenceCall]:
    year = AcademicYear(
        code="PEAK-2026",
        name="Peak load year",
        starts_on=date(2026, 9, 1),
        ends_on=date(2027, 8, 31),
        status=RecordStatus.ACTIVE.value,
    )
    session.add(year)
    session.flush()
    term = Term(
        academic_year_id=year.id,
        code="PEAK-T1",
        name="Peak load term",
        sequence=1,
        starts_on=date(2026, 9, 1),
        ends_on=date(2027, 1, 31),
        inscription_deadline=datetime(2026, 11, 15, 23, 59, tzinfo=UTC),
        enrolment_opens_at=datetime(2026, 9, 1, 8, 0, tzinfo=UTC),
        enrolment_closes_at=datetime(2026, 11, 15, 23, 59, tzinfo=UTC),
        status=RecordStatus.ACTIVE.value,
    )
    session.add(term)
    session.flush()
    call = DefenceCall(
        term_id=term.id,
        code="PEAK-ORD",
        name="Peak ordinary call",
        kind=DefenceCallKind.ORDINARY.value,
        submission_deadline=datetime(2026, 12, 1, 23, 59, tzinfo=UTC),
        enrolment_opens_at=datetime(2026, 9, 1, 8, 0, tzinfo=UTC),
        enrolment_closes_at=datetime(2026, 11, 15, 23, 59, tzinfo=UTC),
        defence_starts_on=date(2026, 12, 1),
        defence_ends_on=date(2027, 1, 31),
        status=RecordStatus.ACTIVE.value,
    )
    session.add(call)
    session.flush()
    return term, call


def seed_peak_call(database: Database, *, prefix: str = "peak") -> PeakCall:
    """Insert the peak-call population and return its scope identifiers."""

    with database.write_session() as session:
        degrees = (
            Degree(
                code=f"{prefix.upper()}-UG",
                name="Peak undergraduate degree",
                level="UNDERGRADUATE",
                tfe_credits=12,
                status=RecordStatus.ACTIVE.value,
            ),
            Degree(
                code=f"{prefix.upper()}-MS",
                name="Peak master degree",
                level="MASTER",
                tfe_credits=12,
                status=RecordStatus.ACTIVE.value,
            ),
        )
        areas = [
            KnowledgeArea(code=f"{prefix.upper()}-AREA-{index}", name=f"Peak area {index}")
            for index in range(AREA_COUNT)
        ]
        session.add_all([*degrees, *areas])
        session.flush()

        term, call = _peak_term(session)
        teacher_ids: list[str] = []
        for index in range(PEAK_TEACHERS):
            person = Person(
                first_name=f"Teacher{index}",
                last_name="Peak",
                email=f"{prefix}.teacher{index:03d}@example.com",
            )
            session.add(person)
            session.flush()
            teacher = Teacher(
                person_id=person.id,
                full_time=index not in PART_TIME,
                status=RecordStatus.ACTIVE.value,
            )
            session.add(teacher)
            session.flush()
            teacher_ids.append(teacher.id)
            area_indexes, degree_indexes, _full_time, factor = _teacher_shape(index)
            for area_index in area_indexes:
                session.add(TeacherArea(teacher_id=teacher.id, area_id=areas[area_index].id))
            for degree_index in degree_indexes:
                session.add(
                    TeacherDegree(teacher_id=teacher.id, degree_id=degrees[degree_index].id)
                )
            if factor != "1":
                session.add(
                    TeacherAvailabilityExclusion(
                        teacher_id=teacher.id,
                        term_id=term.id,
                        defence_call_id=None if factor == "0.5" else call.id,
                        reason_category=TeacherAvailabilityReason.REDUCED_LOAD.value,
                        capacity_factor=Decimal(factor),
                        status=TeacherAvailabilityStatus.ACTIVE.value,
                    )
                )

        for index in range(PEAK_TARGETS):
            main_area = areas[index % AREA_COUNT]
            secondary_area = areas[(index + 2) % AREA_COUNT]
            degree = degrees[index % 2]
            person = Person(
                first_name=f"Student{index}",
                last_name="Peak",
                email=f"{prefix}.student{index:04d}@example.com",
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
            topic = ThesisTopic(
                owner_teacher_id=teacher_ids[(index * 7) % PEAK_TEACHERS],
                title=f"Peak thesis {index}",
                abstract="Peak load scenario thesis.",
                modality="A",
                main_area_id=main_area.id,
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
                main_area_id=main_area.id,
                secondary_area_id=secondary_area.id,
                credits=12,
                registrar_reference=f"{prefix.upper()}-THESIS-{index:04d}",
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
                ThesisSupervisor(
                    thesis_id=thesis.id,
                    teacher_id=teacher_ids[(index * 7) % PEAK_TEACHERS],
                    role="ADVISOR",
                )
            )
            task = RegistrarTask(
                task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
                status=RegistrarTaskStatus.COMPLETED.value,
                thesis_id=thesis.id,
                student_name=person.display_name,
                degree_codes=degree.code,
                title=thesis.title,
                modality=thesis.modality,
                credits=thesis.credits,
                approver_name="Peak Advisor",
                dedupe_key=f"{prefix}-task-{index:04d}",
            )
            session.add(task)
            session.flush()
            event = RegistrarEvent(
                task_id=task.id,
                thesis_id=thesis.id,
                student_id=student.id,
                event_type=RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
                status=RegistrarEventStatus.APPLIED.value,
                external_reference=f"{prefix.upper()}-INSC-{index:04d}",
                academic_year_id=term.academic_year_id,
                dedupe_key=f"{prefix}-event-{index:04d}",
                applied_at=utc_now(),
            )
            session.add(event)
            session.flush()
            enrolment = TermEnrolment(
                student_id=student.id,
                thesis_id=thesis.id,
                term_id=term.id,
                status=TermEnrolmentStatus.ACTIVE.value,
            )
            session.add(enrolment)
            session.flush()
            session.add(
                ThesisAttempt(
                    term_enrolment_id=enrolment.id,
                    thesis_id=thesis.id,
                    student_id=student.id,
                    term_id=term.id,
                    call_id=call.id,
                    status=ThesisAttemptStatus.ENROLLED.value,
                    enrolment_source=ThesisAttemptEnrolmentSource.ORDINARY.value,
                    enrolment_confirmed_at=utc_now(),
                    registrar_event_id=event.id,
                )
            )
            if index % 50 == 0:
                session.flush()

        target_count = session.scalar(
            select(func.count()).select_from(ThesisAttempt).where(ThesisAttempt.call_id == call.id)
        )
        return PeakCall(
            term_id=term.id,
            call_id=call.id,
            degree_ids=(degrees[0].id, degrees[1].id),
            teacher_count=len(teacher_ids),
            target_count=int(target_count or 0),
        )
