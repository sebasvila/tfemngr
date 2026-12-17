"""Persistence helpers for academic reference data."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    DefenceSlot,
    DefenceSlotPattern,
    Degree,
    DoubleDegreeBase,
    KnowledgeArea,
    Room,
    RoomBlackout,
    Term,
)
from backend.shared.domain import RecordStatus


def _like(value: str) -> str:
    return f"%{value.strip()}%"


def get_academic_year(session: Session, academic_year_id: str) -> AcademicYear | None:
    return session.get(AcademicYear, academic_year_id)


def get_academic_year_by_code(session: Session, code: str) -> AcademicYear | None:
    return session.scalar(select(AcademicYear).where(AcademicYear.code == code))


def list_academic_years(
    session: Session,
    *,
    search: str | None,
    status: RecordStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[AcademicYear], int]:
    conditions: list[Any] = []
    if search and search.strip():
        pattern = _like(search)
        conditions.append(or_(AcademicYear.code.ilike(pattern), AcademicYear.name.ilike(pattern)))
    if status is not None:
        conditions.append(AcademicYear.status == status.value)
    return _page(
        session,
        AcademicYear,
        conditions=conditions,
        order_by=[AcademicYear.starts_on.desc(), AcademicYear.code],
        limit=limit,
        offset=offset,
    )


def terms_for_year(session: Session, academic_year_id: str) -> list[Term]:
    return list(
        session.scalars(
            select(Term)
            .where(Term.academic_year_id == academic_year_id)
            .order_by(Term.sequence, Term.code)
        ).all()
    )


def get_term(session: Session, term_id: str) -> Term | None:
    return session.get(Term, term_id)


def get_term_by_code(
    session: Session,
    *,
    academic_year_id: str,
    code: str,
) -> Term | None:
    return session.scalar(
        select(Term).where(Term.academic_year_id == academic_year_id, Term.code == code)
    )


def get_term_by_sequence(
    session: Session,
    *,
    academic_year_id: str,
    sequence: int,
) -> Term | None:
    return session.scalar(
        select(Term).where(Term.academic_year_id == academic_year_id, Term.sequence == sequence)
    )


def list_terms(
    session: Session,
    *,
    academic_year_id: str | None,
    search: str | None,
    status: RecordStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[Term], int]:
    conditions: list[Any] = []
    if academic_year_id:
        conditions.append(Term.academic_year_id == academic_year_id)
    if search and search.strip():
        pattern = _like(search)
        conditions.append(or_(Term.code.ilike(pattern), Term.name.ilike(pattern)))
    if status is not None:
        conditions.append(Term.status == status.value)
    return _page(
        session,
        Term,
        conditions=conditions,
        order_by=[Term.starts_on.desc(), Term.sequence],
        limit=limit,
        offset=offset,
    )


def get_degree(session: Session, degree_id: str) -> Degree | None:
    return session.get(Degree, degree_id)


def degrees_by_ids(session: Session, degree_ids: list[str]) -> dict[str, Degree]:
    """Load degrees in one query."""

    unique_ids = list(dict.fromkeys(degree_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(select(Degree).where(Degree.id.in_(unique_ids))).all()
    return {row.id: row for row in rows}


def get_degree_by_code(session: Session, code: str) -> Degree | None:
    return session.scalar(select(Degree).where(Degree.code == code))


def is_base_degree(session: Session, degree_id: str) -> bool:
    return (
        session.scalar(
            select(DoubleDegreeBase.id).where(DoubleDegreeBase.base_degree_id == degree_id).limit(1)
        )
        is not None
    )


def double_degrees_for_base_degree(
    session: Session,
    base_degree_id: str,
) -> list[Degree]:
    return list(
        session.scalars(
            select(Degree)
            .join(DoubleDegreeBase, DoubleDegreeBase.double_degree_id == Degree.id)
            .where(DoubleDegreeBase.base_degree_id == base_degree_id)
            .order_by(Degree.code)
        ).all()
    )


def base_degrees_for_double_degree(
    session: Session,
    double_degree_id: str,
) -> list[Degree]:
    return list(
        session.scalars(
            select(Degree)
            .join(DoubleDegreeBase, DoubleDegreeBase.base_degree_id == Degree.id)
            .where(DoubleDegreeBase.double_degree_id == double_degree_id)
            .order_by(DoubleDegreeBase.position)
        ).all()
    )


def base_degrees_for_double_degrees(
    session: Session,
    double_degree_ids: list[str],
) -> dict[str, list[Degree]]:
    """Load the base degrees of several double degrees in one query."""

    unique_ids = list(dict.fromkeys(double_degree_ids))
    if not unique_ids:
        return {}
    rows = session.execute(
        select(DoubleDegreeBase.double_degree_id, Degree)
        .join(Degree, Degree.id == DoubleDegreeBase.base_degree_id)
        .where(DoubleDegreeBase.double_degree_id.in_(unique_ids))
        .order_by(DoubleDegreeBase.double_degree_id, DoubleDegreeBase.position)
    ).all()
    bases: dict[str, list[Degree]] = {}
    for double_degree_id, degree in rows:
        bases.setdefault(double_degree_id, []).append(degree)
    return bases


def list_degrees(
    session: Session,
    *,
    search: str | None,
    status: RecordStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[Degree], int]:
    conditions: list[Any] = []
    if search and search.strip():
        pattern = _like(search)
        conditions.append(or_(Degree.code.ilike(pattern), Degree.name.ilike(pattern)))
    if status is not None:
        conditions.append(Degree.status == status.value)
    return _page(
        session,
        Degree,
        conditions=conditions,
        order_by=[Degree.name, Degree.code],
        limit=limit,
        offset=offset,
    )


def get_knowledge_area(session: Session, area_id: str) -> KnowledgeArea | None:
    return session.get(KnowledgeArea, area_id)


def areas_by_ids(session: Session, area_ids: list[str]) -> dict[str, KnowledgeArea]:
    """Load knowledge areas in one query."""

    unique_ids = list(dict.fromkeys(area_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(select(KnowledgeArea).where(KnowledgeArea.id.in_(unique_ids))).all()
    return {row.id: row for row in rows}


def get_knowledge_area_by_code(session: Session, code: str) -> KnowledgeArea | None:
    return session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == code))


def list_knowledge_areas(
    session: Session,
    *,
    search: str | None,
    status: RecordStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[KnowledgeArea], int]:
    conditions: list[Any] = []
    if search and search.strip():
        pattern = _like(search)
        conditions.append(
            or_(
                KnowledgeArea.code.ilike(pattern),
                KnowledgeArea.name.ilike(pattern),
                KnowledgeArea.description.ilike(pattern),
            )
        )
    if status is not None:
        conditions.append(KnowledgeArea.status == status.value)
    return _page(
        session,
        KnowledgeArea,
        conditions=conditions,
        order_by=[KnowledgeArea.name, KnowledgeArea.code],
        limit=limit,
        offset=offset,
    )


def calls_for_term(session: Session, term_id: str) -> list[DefenceCall]:
    return list(
        session.scalars(
            select(DefenceCall)
            .where(DefenceCall.term_id == term_id)
            .order_by(DefenceCall.submission_deadline, DefenceCall.code)
        ).all()
    )


def get_defence_call(session: Session, call_id: str) -> DefenceCall | None:
    return session.get(DefenceCall, call_id)


def get_defence_call_by_code(
    session: Session,
    *,
    term_id: str,
    code: str,
) -> DefenceCall | None:
    return session.scalar(
        select(DefenceCall).where(DefenceCall.term_id == term_id, DefenceCall.code == code)
    )


def ordinary_call_exists(
    session: Session,
    *,
    term_id: str,
    exclude_call_id: str | None = None,
) -> bool:
    statement = (
        select(func.count())
        .select_from(DefenceCall)
        .where(
            DefenceCall.term_id == term_id,
            DefenceCall.kind == "ORDINARY",
        )
    )
    if exclude_call_id is not None:
        statement = statement.where(DefenceCall.id != exclude_call_id)
    return int(session.scalar(statement) or 0) > 0


def list_defence_calls(
    session: Session,
    *,
    term_id: str | None,
    search: str | None,
    status: RecordStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[DefenceCall], int]:
    conditions: list[Any] = []
    if term_id:
        conditions.append(DefenceCall.term_id == term_id)
    if search and search.strip():
        pattern = _like(search)
        conditions.append(or_(DefenceCall.code.ilike(pattern), DefenceCall.name.ilike(pattern)))
    if status is not None:
        conditions.append(DefenceCall.status == status.value)
    return _page(
        session,
        DefenceCall,
        conditions=conditions,
        order_by=[DefenceCall.submission_deadline.desc(), DefenceCall.code],
        limit=limit,
        offset=offset,
    )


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


def get_room(session: Session, room_id: str) -> Room | None:
    return session.get(Room, room_id)


def get_room_by_code(session: Session, code: str) -> Room | None:
    return session.scalar(select(Room).where(Room.code == code))


def list_rooms(
    session: Session,
    *,
    search: str | None,
    status: RecordStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[Room], int]:
    conditions: list[Any] = []
    if search and search.strip():
        pattern = _like(search)
        conditions.append(or_(Room.code.ilike(pattern), Room.name.ilike(pattern)))
    if status is not None:
        conditions.append(Room.status == status.value)
    return _page(
        session,
        Room,
        conditions=conditions,
        order_by=[Room.code],
        limit=limit,
        offset=offset,
    )


def get_slot_pattern(session: Session, call_id: str) -> DefenceSlotPattern | None:
    return session.scalar(select(DefenceSlotPattern).where(DefenceSlotPattern.call_id == call_id))


def list_slots(
    session: Session,
    *,
    call_id: str,
    slot_date: date | None,
    limit: int,
    offset: int,
) -> tuple[list[DefenceSlot], int]:
    conditions: list[Any] = [DefenceSlot.call_id == call_id]
    if slot_date is not None:
        conditions.append(DefenceSlot.slot_date == slot_date)
    return _page(
        session,
        DefenceSlot,
        conditions=conditions,
        order_by=[DefenceSlot.slot_date, DefenceSlot.start_time],
        limit=limit,
        offset=offset,
    )


def get_slot(session: Session, slot_id: str) -> DefenceSlot | None:
    return session.get(DefenceSlot, slot_id)


def get_room_blackout(session: Session, blackout_id: str) -> RoomBlackout | None:
    return session.get(RoomBlackout, blackout_id)


def list_room_blackouts(
    session: Session,
    *,
    call_id: str,
    room_id: str | None,
    limit: int,
    offset: int,
) -> tuple[list[RoomBlackout], int]:
    conditions: list[Any] = [RoomBlackout.call_id == call_id]
    if room_id:
        conditions.append(RoomBlackout.room_id == room_id)
    return _page(
        session,
        RoomBlackout,
        conditions=conditions,
        order_by=[RoomBlackout.created_at, RoomBlackout.id],
        limit=limit,
        offset=offset,
    )
