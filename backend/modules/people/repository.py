"""Persistence helpers for people records."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from backend.modules.people.models import (
    ExternalPerson,
    Person,
    Student,
    StudentTopicRequestAccess,
    Teacher,
    TeacherArea,
    TeacherAvailabilityExclusion,
    TeacherDegree,
)
from backend.shared.domain import (
    RecordStatus,
    TeacherAvailabilityStatus,
)


def _like(value: str) -> str:
    return f"%{value.strip()}%"


def get_student(session: Session, student_id: str) -> Student | None:
    return session.get(Student, student_id)


def students_by_ids(session: Session, student_ids: list[str]) -> dict[str, Student]:
    """Load students in one query, preserving the caller's id lookup shape."""

    unique_ids = list(dict.fromkeys(student_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(select(Student).where(Student.id.in_(unique_ids))).all()
    return {row.id: row for row in rows}


def teachers_by_ids(session: Session, teacher_ids: list[str]) -> dict[str, Teacher]:
    """Load teachers in one query."""

    unique_ids = list(dict.fromkeys(teacher_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(select(Teacher).where(Teacher.id.in_(unique_ids))).all()
    return {row.id: row for row in rows}


def external_persons_by_ids(
    session: Session,
    external_person_ids: list[str],
) -> dict[str, ExternalPerson]:
    """Load external advisor profiles in one query."""

    unique_ids = list(dict.fromkeys(external_person_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(select(ExternalPerson).where(ExternalPerson.id.in_(unique_ids))).all()
    return {row.id: row for row in rows}


def get_person(session: Session, person_id: str) -> Person | None:
    return session.get(Person, person_id)


def get_person_by_email(session: Session, email: str) -> Person | None:
    return session.scalar(select(Person).where(Person.email == email.strip().lower()))


def get_student_by_email(session: Session, email: str) -> Student | None:
    return session.scalar(
        select(Student).join(Person, Person.id == Student.person_id).where(Person.email == email)
    )


def get_student_by_id_card(session: Session, id_card_number: str) -> Student | None:
    return session.scalar(
        select(Student)
        .join(Person, Person.id == Student.person_id)
        .where(Person.id_card_number == id_card_number)
    )


def get_student_by_registrar_user_id(session: Session, reference: str) -> Student | None:
    return session.scalar(select(Student).where(Student.registrar_user_id == reference))


def list_students(
    session: Session,
    *,
    search: str | None,
    status: RecordStatus | None,
    degree_id: str | None,
    limit: int,
    offset: int,
) -> tuple[list[Student], int]:
    conditions: list[Any] = []
    if search and search.strip():
        pattern = _like(search)
        conditions.append(
            or_(
                Person.first_name.ilike(pattern),
                Person.last_name.ilike(pattern),
                Person.email.ilike(pattern),
                Person.id_card_number.ilike(pattern),
                Student.registrar_user_id.ilike(pattern),
            )
        )
    if status is not None:
        conditions.append(Student.status == status.value)
    if degree_id:
        conditions.append(Student.degree_id == degree_id)
    count_statement = (
        select(func.count()).select_from(Student).join(Person, Person.id == Student.person_id)
    )
    statement = select(Student).join(Person, Person.id == Student.person_id)
    if conditions:
        count_statement = count_statement.where(*conditions)
        statement = statement.where(*conditions)
    total = int(session.scalar(count_statement) or 0)
    rows = list(
        session.scalars(
            statement.order_by(Person.last_name, Person.first_name, Person.email, Student.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def get_teacher(session: Session, teacher_id: str) -> Teacher | None:
    return session.get(Teacher, teacher_id)


def get_teacher_by_email(session: Session, email: str) -> Teacher | None:
    return session.scalar(
        select(Teacher).join(Person, Person.id == Teacher.person_id).where(Person.email == email)
    )


def list_teachers(
    session: Session,
    *,
    search: str | None,
    status: RecordStatus | None,
    area_id: str | None,
    degree_id: str | None,
    limit: int,
    offset: int,
) -> tuple[list[Teacher], int]:
    conditions: list[Any] = []
    if search and search.strip():
        pattern = _like(search)
        conditions.append(
            or_(
                Person.first_name.ilike(pattern),
                Person.last_name.ilike(pattern),
                Person.email.ilike(pattern),
            )
        )
    if status is not None:
        conditions.append(Teacher.status == status.value)
    if area_id:
        conditions.append(
            Teacher.id.in_(select(TeacherArea.teacher_id).where(TeacherArea.area_id == area_id))
        )
    if degree_id:
        conditions.append(
            Teacher.id.in_(
                select(TeacherDegree.teacher_id).where(TeacherDegree.degree_id == degree_id)
            )
        )
    count_statement = (
        select(func.count()).select_from(Teacher).join(Person, Person.id == Teacher.person_id)
    )
    statement = select(Teacher).join(Person, Person.id == Teacher.person_id)
    if conditions:
        count_statement = count_statement.where(*conditions)
        statement = statement.where(*conditions)
    total = int(session.scalar(count_statement) or 0)
    rows = list(
        session.scalars(
            statement.order_by(Person.last_name, Person.first_name, Person.email, Teacher.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def area_ids_for_teachers(session: Session, teacher_ids: list[str]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    if not teacher_ids:
        return grouped
    rows = session.execute(
        select(TeacherArea.teacher_id, TeacherArea.area_id)
        .where(TeacherArea.teacher_id.in_(teacher_ids))
        .order_by(TeacherArea.area_id)
    ).all()
    for teacher_id, area_id in rows:
        grouped[teacher_id].append(area_id)
    return grouped


def degree_ids_for_teachers(session: Session, teacher_ids: list[str]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    if not teacher_ids:
        return grouped
    rows = session.execute(
        select(TeacherDegree.teacher_id, TeacherDegree.degree_id)
        .where(TeacherDegree.teacher_id.in_(teacher_ids))
        .order_by(TeacherDegree.degree_id)
    ).all()
    for teacher_id, degree_id in rows:
        grouped[teacher_id].append(degree_id)
    return grouped


def set_teacher_areas(session: Session, *, teacher_id: str, area_ids: list[str]) -> None:
    session.execute(delete(TeacherArea).where(TeacherArea.teacher_id == teacher_id))
    for area_id in sorted(set(area_ids)):
        session.add(TeacherArea(teacher_id=teacher_id, area_id=area_id))


def set_teacher_degrees(session: Session, *, teacher_id: str, degree_ids: list[str]) -> None:
    session.execute(delete(TeacherDegree).where(TeacherDegree.teacher_id == teacher_id))
    for degree_id in sorted(set(degree_ids)):
        session.add(TeacherDegree(teacher_id=teacher_id, degree_id=degree_id))


def get_external_person(session: Session, person_id: str) -> ExternalPerson | None:
    return session.get(ExternalPerson, person_id)


def list_external_persons(
    session: Session,
    *,
    search: str | None,
    status: RecordStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[ExternalPerson], int]:
    conditions: list[Any] = []
    if search and search.strip():
        pattern = _like(search)
        conditions.append(
            or_(
                Person.first_name.ilike(pattern),
                Person.last_name.ilike(pattern),
                Person.email.ilike(pattern),
                ExternalPerson.organisation.ilike(pattern),
            )
        )
    if status is not None:
        conditions.append(ExternalPerson.status == status.value)
    count_statement = (
        select(func.count())
        .select_from(ExternalPerson)
        .join(Person, Person.id == ExternalPerson.person_id)
    )
    statement = select(ExternalPerson).join(Person, Person.id == ExternalPerson.person_id)
    if conditions:
        count_statement = count_statement.where(*conditions)
        statement = statement.where(*conditions)
    total = int(session.scalar(count_statement) or 0)
    rows = list(
        session.scalars(
            statement.order_by(Person.last_name, Person.first_name, Person.email, ExternalPerson.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def linked_profile_exists(
    session: Session,
    *,
    person_id: str,
    exclude_student_id: str | None = None,
    exclude_teacher_id: str | None = None,
) -> bool:
    student_statement = (
        select(func.count()).select_from(Student).where(Student.person_id == person_id)
    )
    if exclude_student_id is not None:
        student_statement = student_statement.where(Student.id != exclude_student_id)
    if int(session.scalar(student_statement) or 0) > 0:
        return True
    teacher_statement = (
        select(func.count()).select_from(Teacher).where(Teacher.person_id == person_id)
    )
    if exclude_teacher_id is not None:
        teacher_statement = teacher_statement.where(Teacher.id != exclude_teacher_id)
    return int(session.scalar(teacher_statement) or 0) > 0


def _page(
    session: Session,
    model: type[Any],
    *,
    conditions: list[Any],
    order_by: list[Any],
    limit: int,
    offset: int,
) -> tuple[list[Any], int]:
    count_statement = select(func.count()).select_from(model)
    statement = select(model)
    if conditions:
        count_statement = count_statement.where(*conditions)
        statement = statement.where(*conditions)
    total = int(session.scalar(count_statement) or 0)
    rows = list(session.scalars(statement.order_by(*order_by).limit(limit).offset(offset)).all())
    return rows, total


def get_student_topic_request_access(
    session: Session,
    student_id: str,
) -> StudentTopicRequestAccess | None:
    """Return the topic-request access row for a student."""

    return session.scalar(
        select(StudentTopicRequestAccess).where(StudentTopicRequestAccess.student_id == student_id)
    )


def get_teacher_availability(
    session: Session,
    exclusion_id: str,
) -> TeacherAvailabilityExclusion | None:
    """Return one teacher availability exclusion."""

    return session.get(TeacherAvailabilityExclusion, exclusion_id)


def list_active_teacher_availability(
    session: Session,
    *,
    teacher_id: str,
    term_id: str,
) -> list[TeacherAvailabilityExclusion]:
    """Return the active exclusions for a teacher in one term."""

    return list(
        session.scalars(
            select(TeacherAvailabilityExclusion).where(
                TeacherAvailabilityExclusion.teacher_id == teacher_id,
                TeacherAvailabilityExclusion.term_id == term_id,
                TeacherAvailabilityExclusion.status == TeacherAvailabilityStatus.ACTIVE.value,
            )
        )
    )


def list_teacher_availability(
    session: Session,
    *,
    teacher_id: str | None,
    term_id: str | None,
    defence_call_id: str | None,
    status: TeacherAvailabilityStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[TeacherAvailabilityExclusion], int]:
    """List exclusions, newest first, with optional scope filters."""

    conditions: list[Any] = []
    if teacher_id:
        conditions.append(TeacherAvailabilityExclusion.teacher_id == teacher_id)
    if term_id:
        conditions.append(TeacherAvailabilityExclusion.term_id == term_id)
    if defence_call_id:
        conditions.append(TeacherAvailabilityExclusion.defence_call_id == defence_call_id)
    if status is not None:
        conditions.append(TeacherAvailabilityExclusion.status == status.value)
    count_statement = select(func.count()).select_from(TeacherAvailabilityExclusion)
    statement = select(TeacherAvailabilityExclusion)
    if conditions:
        count_statement = count_statement.where(*conditions)
        statement = statement.where(*conditions)
    total = int(session.scalar(count_statement) or 0)
    rows = list(
        session.scalars(
            statement.order_by(
                TeacherAvailabilityExclusion.created_at.desc(),
                TeacherAvailabilityExclusion.id,
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def get_student_by_person_id(session: Session, person_id: str) -> Student | None:
    """Return the student profile linked to a person."""

    return session.scalar(select(Student).where(Student.person_id == person_id))


def get_teacher_by_person_id(session: Session, person_id: str) -> Teacher | None:
    """Return the teacher profile linked to a person."""

    return session.scalar(select(Teacher).where(Teacher.person_id == person_id))
