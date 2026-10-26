"""Persistence helpers for people records."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from backend.modules.people.models import (
    ExternalPerson,
    Student,
    Teacher,
    TeacherArea,
    TeacherDegree,
)
from backend.shared.domain import RecordStatus


def _like(value: str) -> str:
    return f"%{value.strip()}%"


def get_student(session: Session, student_id: str) -> Student | None:
    return session.get(Student, student_id)


def get_student_by_email(session: Session, email: str) -> Student | None:
    return session.scalar(select(Student).where(Student.email == email))


def get_student_by_id_card(session: Session, id_card_number: str) -> Student | None:
    return session.scalar(select(Student).where(Student.id_card_number == id_card_number))


def get_student_by_registrar_reference(session: Session, reference: str) -> Student | None:
    return session.scalar(select(Student).where(Student.registrar_reference == reference))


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
                Student.first_name.ilike(pattern),
                Student.last_name.ilike(pattern),
                Student.email.ilike(pattern),
                Student.id_card_number.ilike(pattern),
                Student.registrar_reference.ilike(pattern),
            )
        )
    if status is not None:
        conditions.append(Student.status == status.value)
    if degree_id:
        conditions.append(Student.degree_id == degree_id)
    return _page(
        session,
        Student,
        conditions=conditions,
        order_by=[Student.last_name, Student.first_name, Student.email],
        limit=limit,
        offset=offset,
    )


def get_teacher(session: Session, teacher_id: str) -> Teacher | None:
    return session.get(Teacher, teacher_id)


def get_teacher_by_email(session: Session, email: str) -> Teacher | None:
    return session.scalar(select(Teacher).where(Teacher.email == email))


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
                Teacher.first_name.ilike(pattern),
                Teacher.last_name.ilike(pattern),
                Teacher.email.ilike(pattern),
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
    return _page(
        session,
        Teacher,
        conditions=conditions,
        order_by=[Teacher.last_name, Teacher.first_name, Teacher.email],
        limit=limit,
        offset=offset,
    )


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
                ExternalPerson.first_name.ilike(pattern),
                ExternalPerson.last_name.ilike(pattern),
                ExternalPerson.email.ilike(pattern),
                ExternalPerson.organisation.ilike(pattern),
            )
        )
    if status is not None:
        conditions.append(ExternalPerson.status == status.value)
    return _page(
        session,
        ExternalPerson,
        conditions=conditions,
        order_by=[ExternalPerson.last_name, ExternalPerson.first_name, ExternalPerson.email],
        limit=limit,
        offset=offset,
    )


def linked_profile_exists(
    session: Session,
    *,
    user_id: str,
    exclude_student_id: str | None = None,
    exclude_teacher_id: str | None = None,
) -> bool:
    student_statement = select(func.count()).select_from(Student).where(Student.user_id == user_id)
    if exclude_student_id is not None:
        student_statement = student_statement.where(Student.id != exclude_student_id)
    if int(session.scalar(student_statement) or 0) > 0:
        return True
    teacher_statement = select(func.count()).select_from(Teacher).where(Teacher.user_id == user_id)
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
