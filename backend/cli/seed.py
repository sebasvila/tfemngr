"""Idempotent synthetic seed data for development and tests."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.config import settings
from backend.modules.admin import models as admin_models  # noqa: F401
from backend.modules.admin.repository import SettingRepository
from backend.modules.audit import models as audit_models  # noqa: F401
from backend.modules.identity import models as identity_models  # noqa: F401
from backend.modules.identity.provisioning import provision_person_account
from backend.modules.people.models import (
    ExternalPerson,
    Person,
    Student,
    Teacher,
    TeacherArea,
    TeacherDegree,
)
from backend.modules.people.topic_access import ensure_student_topic_request_access
from backend.modules.reference.models import AcademicYear, DefenceCall, Degree, KnowledgeArea, Term
from backend.platform.db import Database
from backend.platform.logging import configure_logging
from backend.platform.schema import require_current_schema
from backend.shared.domain import DefenceCallKind, DegreeLevel, RecordStatus

logger = logging.getLogger(__name__)

FOUNDATION_SETTINGS: tuple[tuple[str, str, str], ...] = (
    (
        "foundation.site_name",
        "OficinaTFE",
        "Name shown by the application shell.",
    ),
    (
        "foundation.default_locale",
        "ca",
        "Default interface locale. Catalan is the primary language.",
    ),
    (
        "foundation.timezone",
        "Europe/Andorra",
        "School timezone used to render dates and deadlines.",
    ),
)

SEED_ACADEMIC_YEAR = {
    "code": "2026-2027",
    "name": "2026–2027",
    "starts_on": date(2026, 9, 1),
    "ends_on": date(2027, 8, 31),
}

SEED_TERMS: tuple[dict[str, object], ...] = (
    {
        "code": "T1",
        "name": "First term",
        "sequence": 1,
        "starts_on": date(2026, 9, 14),
        "ends_on": date(2027, 1, 31),
        "inscription_deadline": datetime(2026, 11, 30, 23, 59, tzinfo=UTC),
        "enrolment_opens_at": datetime(2026, 9, 1, 8, 0, tzinfo=UTC),
        "enrolment_closes_at": datetime(2026, 9, 30, 23, 59, tzinfo=UTC),
    },
    {
        "code": "T2",
        "name": "Second term",
        "sequence": 2,
        "starts_on": date(2027, 2, 1),
        "ends_on": date(2027, 6, 30),
        "inscription_deadline": datetime(2027, 3, 31, 23, 59, tzinfo=UTC),
        "enrolment_opens_at": datetime(2027, 2, 1, 8, 0, tzinfo=UTC),
        "enrolment_closes_at": datetime(2027, 2, 28, 23, 59, tzinfo=UTC),
    },
)

SEED_DEGREES: tuple[dict[str, object], ...] = (
    {
        "code": "GINF",
        "name": "Degree in Computer Engineering",
        "level": DegreeLevel.UNDERGRADUATE,
    },
    {
        "code": "MINF",
        "name": "Master's Degree in Computer Engineering",
        "level": DegreeLevel.MASTER,
    },
)

SEED_AREAS: tuple[dict[str, object], ...] = (
    {
        "code": "CS",
        "name": "Computer Science",
        "description": "Algorithms, systems, and theory of computation.",
    },
    {
        "code": "SE",
        "name": "Software Engineering",
        "description": "Software construction, architecture, and quality.",
    },
    {
        "code": "DS",
        "name": "Data Science",
        "description": "Data management, analytics, and machine learning.",
    },
)

SEED_CALL = {
    "code": "T2-ORD",
    "name": "Ordinary defence call",
    "kind": DefenceCallKind.ORDINARY,
    "submission_deadline": datetime(2027, 5, 15, 23, 59, tzinfo=UTC),
    "enrolment_opens_at": datetime(2027, 2, 1, 8, 0, tzinfo=UTC),
    "enrolment_closes_at": datetime(2027, 2, 28, 23, 59, tzinfo=UTC),
    "defence_starts_on": date(2027, 6, 1),
    "defence_ends_on": date(2027, 6, 19),
}

SEED_TEACHERS: tuple[dict[str, object], ...] = (
    {
        "email": "ana.puig@example.com",
        "first_name": "Ana",
        "last_name": "Puig",
        "full_time": True,
        "area_codes": ("CS", "SE"),
        "degree_codes": ("GINF", "MINF"),
    },
    {
        "email": "jordi.serra@example.com",
        "first_name": "Jordi",
        "last_name": "Serra",
        "full_time": False,
        "area_codes": ("DS",),
        "degree_codes": ("MINF",),
    },
)

SEED_STUDENTS: tuple[dict[str, object], ...] = (
    {
        "email": "laura.vidal@example.com",
        "first_name": "Laura",
        "last_name": "Vidal",
        "id_card_number": "AD-1001",
        "registrar_user_id": "REG-S-1001",
        "degree_code": "GINF",
    },
    {
        "email": "marc.roca@example.com",
        "first_name": "Marc",
        "last_name": "Roca",
        "id_card_number": "AD-1002",
        "registrar_user_id": "REG-S-1002",
        "degree_code": "MINF",
    },
)

SEED_EXTERNAL_PERSONS: tuple[dict[str, object], ...] = (
    {
        "email": "elena.bosch@example.com",
        "first_name": "Elena",
        "last_name": "Bosch",
        "organisation": "Andorra Telecom",
        "notes": "External advisor for industrial data projects.",
    },
)


@dataclass(frozen=True)
class SeedResult:
    """Summary of an idempotent seed run."""

    created: int
    total: int
    reference_created: int = 0
    reference_total: int = 0
    people_created: int = 0
    people_total: int = 0


def _count(session: Session, model: type[object]) -> int:
    return int(session.scalar(select(func.count()).select_from(model)) or 0)


def _seed_reference(
    session: Session,
    *,
    include_master_degree: bool = True,
) -> tuple[int, int]:
    created = 0

    year = session.scalar(
        select(AcademicYear).where(AcademicYear.code == SEED_ACADEMIC_YEAR["code"])
    )
    if year is None:
        year = AcademicYear(
            **SEED_ACADEMIC_YEAR,
            status=RecordStatus.ACTIVE.value,
        )
        session.add(year)
        session.flush()
        created += 1

    terms: dict[str, Term] = {}
    for values in SEED_TERMS:
        term = session.scalar(
            select(Term).where(
                Term.academic_year_id == year.id,
                Term.code == values["code"],
            )
        )
        if term is None:
            term = Term(
                **values,
                academic_year_id=year.id,
                status=RecordStatus.ACTIVE.value,
            )
            session.add(term)
            session.flush()
            created += 1
        terms[str(values["code"])] = term

    degrees: dict[str, Degree] = {}
    for values in SEED_DEGREES:
        if not include_master_degree and values["code"] == "MINF":
            continue
        degree = session.scalar(select(Degree).where(Degree.code == values["code"]))
        if degree is None:
            degree = Degree(**values, status=RecordStatus.ACTIVE.value)
            session.add(degree)
            session.flush()
            created += 1
        degrees[str(values["code"])] = degree

    areas: dict[str, KnowledgeArea] = {}
    for values in SEED_AREAS:
        area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == values["code"]))
        if area is None:
            area = KnowledgeArea(**values, status=RecordStatus.ACTIVE.value)
            session.add(area)
            session.flush()
            created += 1
        areas[str(values["code"])] = area

    term = terms[str(SEED_TERMS[1]["code"])]
    call = session.scalar(
        select(DefenceCall).where(
            DefenceCall.term_id == term.id,
            DefenceCall.code == SEED_CALL["code"],
        )
    )
    if call is None:
        call = DefenceCall(
            **SEED_CALL,
            term_id=term.id,
            status=RecordStatus.ACTIVE.value,
        )
        session.add(call)
        session.flush()
        created += 1

    total = sum(
        _count(session, model) for model in (AcademicYear, Term, Degree, KnowledgeArea, DefenceCall)
    )
    return created, total


def _link_teacher(
    session: Session,
    *,
    teacher: Teacher,
    area_codes: tuple[str, ...],
    degree_codes: tuple[str, ...],
) -> None:
    existing_areas = set(
        session.scalars(
            select(TeacherArea.area_id).where(TeacherArea.teacher_id == teacher.id)
        ).all()
    )
    existing_degrees = set(
        session.scalars(
            select(TeacherDegree.degree_id).where(TeacherDegree.teacher_id == teacher.id)
        ).all()
    )
    for code in area_codes:
        area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == code))
        if area is not None and area.id not in existing_areas:
            session.add(TeacherArea(teacher_id=teacher.id, area_id=area.id))
    for code in degree_codes:
        degree = session.scalar(select(Degree).where(Degree.code == code))
        if degree is not None and degree.id not in existing_degrees:
            session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree.id))


def _seed_people(session: Session) -> tuple[int, int]:
    created = 0

    for values in SEED_TEACHERS:
        email = str(values["email"]).strip().lower()
        person = session.scalar(select(Person).where(Person.email == email))
        if person is None:
            person = Person(
                first_name=str(values["first_name"]),
                last_name=str(values["last_name"]),
                email=email,
            )
            session.add(person)
            session.flush()
        teacher = session.scalar(select(Teacher).where(Teacher.person_id == person.id))
        if teacher is None:
            teacher = Teacher(
                person_id=person.id,
                full_time=bool(values["full_time"]),
                status=RecordStatus.ACTIVE.value,
            )
            session.add(teacher)
            session.flush()
            created += 1
        _link_teacher(
            session,
            teacher=teacher,
            area_codes=tuple(values["area_codes"]),  # type: ignore[arg-type]
            degree_codes=tuple(values["degree_codes"]),  # type: ignore[arg-type]
        )
        provision_person_account(
            session,
            person=person,
            settings=settings,
            grants={},
            actor_user_id=None,
            request_id=None,
            send_email=False,
        )

    for values in SEED_STUDENTS:
        email = str(values["email"]).strip().lower()
        person = session.scalar(select(Person).where(Person.email == email))
        if person is None:
            person = Person(
                first_name=str(values["first_name"]),
                last_name=str(values["last_name"]),
                email=email,
                id_card_number=str(values["id_card_number"]),
            )
            session.add(person)
            session.flush()
        student = session.scalar(select(Student).where(Student.person_id == person.id))
        if student is None:
            degree = session.scalar(select(Degree).where(Degree.code == values["degree_code"]))
            if degree is None:
                continue
            student = Student(
                person_id=person.id,
                registrar_user_id=str(values["registrar_user_id"]),
                degree_id=degree.id,
                status=RecordStatus.ACTIVE.value,
            )
            session.add(student)
            session.flush()
            ensure_student_topic_request_access(session, student_id=student.id)
            created += 1
        provision_person_account(
            session,
            person=person,
            settings=settings,
            grants={},
            actor_user_id=None,
            request_id=None,
            send_email=False,
        )

    for values in SEED_EXTERNAL_PERSONS:
        external_email: str | None = (
            str(values["email"]).strip().lower() if values["email"] else None
        )
        person = (
            session.scalar(select(Person).where(Person.email == external_email))
            if external_email
            else None
        )
        if person is None:
            person = Person(
                first_name=str(values["first_name"]),
                last_name=str(values["last_name"]),
                email=external_email,
            )
            session.add(person)
            session.flush()
        external = session.scalar(
            select(ExternalPerson).where(ExternalPerson.person_id == person.id)
        )
        if external is None:
            external = ExternalPerson(
                person_id=person.id,
                organisation=str(values["organisation"]) if values["organisation"] else None,
                notes=str(values["notes"]) if values["notes"] else None,
                status=RecordStatus.ACTIVE.value,
            )
            session.add(external)
            session.flush()
            created += 1

    total = sum(_count(session, model) for model in (Teacher, Student, ExternalPerson))
    return created, total


def seed_database(
    database: Database,
    *,
    include_people: bool = True,
    include_master_degree: bool = True,
) -> SeedResult:
    """Insert or repair the synthetic foundation records.

    Running the function repeatedly leaves exactly the same rows. Existing
    records are only touched when their value or description differs for the
    settings; reference and people records are inserted once and repaired only
    for missing teacher links.

    ``include_people=False`` seeds only settings and reference data. The
    human-verification fixture uses that mode so a disposable stack does not
    inherit development people and external advisors. It also disables the
    unused master's degree with ``include_master_degree=False``.
    """

    created = 0
    with database.write_session() as session:
        repository = SettingRepository(session)
        for key, value, description in FOUNDATION_SETTINGS:
            result = repository.upsert(key=key, value=value, description=description)
            if result.created:
                created += 1
        total = len(repository.list_all())
        reference_created, reference_total = _seed_reference(
            session,
            include_master_degree=include_master_degree,
        )
        if include_people:
            people_created, people_total = _seed_people(session)
        else:
            people_created = 0
            people_total = sum(
                _count(session, model) for model in (Teacher, Student, ExternalPerson)
            )
    return SeedResult(
        created=created,
        total=total,
        reference_created=reference_created,
        reference_total=reference_total,
        people_created=people_created,
        people_total=people_total,
    )


def main() -> None:
    """Apply the seed data to the configured database."""

    configure_logging(settings.log_level)
    database = Database(settings.database_url)
    try:
        require_current_schema(database)
        result = seed_database(database)
        logger.info(
            "seed completed",
            extra={
                "records_created": result.created,
                "records_total": result.total,
                "reference_created": result.reference_created,
                "reference_total": result.reference_total,
                "people_created": result.people_created,
                "people_total": result.people_total,
            },
        )
    finally:
        database.dispose()


if __name__ == "__main__":
    main()
