"""Persistence helpers for thesis topics."""

from __future__ import annotations

from typing import Any

from sqlalchemy import false, func, or_, select
from sqlalchemy.orm import Session

from backend.modules.people import repository as people_repository
from backend.modules.people.models import ExternalPerson, Person, Student, Teacher
from backend.modules.reference.models import Degree, KnowledgeArea
from backend.modules.topics.models import (
    ConfidentialityRequest,
    ThesisTopic,
    ThesisTopicCoadvisor,
    ThesisTopicDegree,
    ThesisTopicExternalAdvisor,
)
from backend.shared.domain import ConfidentialityStatus, ThesisStatus, ThesisTopicStatus


def teacher_for_person(session: Session, person_id: str) -> Teacher | None:
    return session.scalar(select(Teacher).where(Teacher.person_id == person_id))


def student_for_person(session: Session, person_id: str) -> Student | None:
    return session.scalar(select(Student).where(Student.person_id == person_id))


def get_topic(session: Session, topic_id: str) -> ThesisTopic | None:
    return session.get(ThesisTopic, topic_id)


def topic_degrees(session: Session, topic_id: str) -> list[Degree]:
    return list(
        session.scalars(
            select(Degree)
            .join(ThesisTopicDegree, ThesisTopicDegree.degree_id == Degree.id)
            .where(ThesisTopicDegree.topic_id == topic_id)
            .order_by(Degree.code)
        ).all()
    )


def topic_degrees_for_topics(
    session: Session,
    topic_ids: list[str],
) -> dict[str, list[Degree]]:
    """Load offered degrees for several topics in one query."""

    unique_ids = list(dict.fromkeys(topic_ids))
    if not unique_ids:
        return {}
    rows = session.execute(
        select(ThesisTopicDegree.topic_id, Degree)
        .join(Degree, Degree.id == ThesisTopicDegree.degree_id)
        .where(ThesisTopicDegree.topic_id.in_(unique_ids))
        .order_by(ThesisTopicDegree.topic_id, Degree.code)
    ).all()
    grouped: dict[str, list[Degree]] = {}
    for topic_id, degree in rows:
        grouped.setdefault(topic_id, []).append(degree)
    return grouped


def topics_by_ids(session: Session, topic_ids: list[str]) -> dict[str, ThesisTopic]:
    """Load topics in one query."""

    unique_ids = list(dict.fromkeys(topic_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(select(ThesisTopic).where(ThesisTopic.id.in_(unique_ids))).all()
    return {row.id: row for row in rows}


def topic_degree_ids(session: Session, topic_id: str) -> list[str]:
    return list(
        session.scalars(
            select(ThesisTopicDegree.degree_id).where(ThesisTopicDegree.topic_id == topic_id)
        ).all()
    )


def coadvisor_for_topic(
    session: Session,
    topic_id: str,
) -> tuple[ThesisTopicCoadvisor | None, Teacher | ExternalPerson | None]:
    row = session.scalar(
        select(ThesisTopicCoadvisor).where(ThesisTopicCoadvisor.topic_id == topic_id)
    )
    if row is None:
        return None, None
    person = (
        session.get(Teacher, row.teacher_id)
        if row.teacher_id is not None
        else session.get(ExternalPerson, row.external_person_id)
    )
    return row, person


def external_advisor_for_topic(
    session: Session,
    topic_id: str,
) -> ExternalPerson | None:
    return session.scalar(
        select(ExternalPerson)
        .join(
            ThesisTopicExternalAdvisor,
            ThesisTopicExternalAdvisor.external_person_id == ExternalPerson.id,
        )
        .where(ThesisTopicExternalAdvisor.topic_id == topic_id)
    )


def coadvisors_for_topics(
    session: Session,
    topic_ids: list[str],
) -> dict[str, tuple[ThesisTopicCoadvisor, Teacher | ExternalPerson]]:
    """Load co-advisor rows and their linked people for several topics."""

    unique_ids = list(dict.fromkeys(topic_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(
        select(ThesisTopicCoadvisor).where(ThesisTopicCoadvisor.topic_id.in_(unique_ids))
    ).all()
    teacher_ids = [row.teacher_id for row in rows if row.teacher_id is not None]
    external_ids = [row.external_person_id for row in rows if row.external_person_id is not None]
    teachers = people_repository.teachers_by_ids(session, teacher_ids)
    externals = people_repository.external_persons_by_ids(session, external_ids)
    result: dict[str, tuple[ThesisTopicCoadvisor, Teacher | ExternalPerson]] = {}
    for row in rows:
        person: Teacher | ExternalPerson | None
        if row.teacher_id is not None:
            person = teachers.get(row.teacher_id)
        elif row.external_person_id is not None:
            person = externals.get(row.external_person_id)
        else:
            person = None
        if person is not None:
            result[row.topic_id] = (row, person)
    return result


def external_advisors_for_topics(
    session: Session,
    topic_ids: list[str],
) -> dict[str, ExternalPerson]:
    """Load external advisors for several topics in one query."""

    unique_ids = list(dict.fromkeys(topic_ids))
    if not unique_ids:
        return {}
    rows = session.execute(
        select(ThesisTopicExternalAdvisor.topic_id, ExternalPerson)
        .join(
            ExternalPerson,
            ExternalPerson.id == ThesisTopicExternalAdvisor.external_person_id,
        )
        .where(ThesisTopicExternalAdvisor.topic_id.in_(unique_ids))
    ).all()
    advisors: dict[str, ExternalPerson] = {}
    for topic_id, person in rows:
        advisors[topic_id] = person
    return advisors


def confidentiality_for_topic(
    session: Session,
    topic_id: str,
) -> ConfidentialityRequest | None:
    return session.scalar(
        select(ConfidentialityRequest).where(ConfidentialityRequest.topic_id == topic_id)
    )


def confidentiality_for_topics(
    session: Session,
    topic_ids: list[str],
) -> dict[str, ConfidentialityRequest]:
    """Load confidentiality requests for several topics in one query."""

    unique_ids = list(dict.fromkeys(topic_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(
        select(ConfidentialityRequest).where(ConfidentialityRequest.topic_id.in_(unique_ids))
    ).all()
    return {row.topic_id: row for row in rows}


def get_confidentiality(
    session: Session,
    request_id: str,
) -> ConfidentialityRequest | None:
    return session.get(ConfidentialityRequest, request_id)


def list_confidentiality_requests(
    session: Session,
    *,
    status: ConfidentialityStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[ConfidentialityRequest], int]:
    conditions: list[Any] = []
    if status is not None:
        conditions.append(ConfidentialityRequest.status == status.value)
    total = (
        session.scalar(select(func.count()).select_from(ConfidentialityRequest).where(*conditions))
        or 0
    )
    rows = list(
        session.scalars(
            select(ConfidentialityRequest)
            .where(*conditions)
            .order_by(
                ConfidentialityRequest.created_at,
                ConfidentialityRequest.id,
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def _owner_search_condition(pattern: str) -> Any:
    return ThesisTopic.owner_teacher_id.in_(
        select(Teacher.id)
        .join(Person, Person.id == Teacher.person_id)
        .where(
            or_(
                Person.first_name.ilike(pattern),
                Person.last_name.ilike(pattern),
                (Person.first_name + " " + Person.last_name).ilike(pattern),
                Person.email.ilike(pattern),
            )
        )
    )


def list_topics(
    session: Session,
    *,
    teacher_id: str | None,
    status: ThesisTopicStatus | None,
    degree_id: str | None = None,
    assigned: bool | None = None,
    search: str | None,
    limit: int,
    offset: int,
) -> tuple[list[ThesisTopic], int]:
    conditions: list[Any] = []
    if teacher_id is not None:
        conditions.append(
            or_(
                ThesisTopic.owner_teacher_id == teacher_id,
                ThesisTopic.id.in_(
                    select(ThesisTopicCoadvisor.topic_id).where(
                        ThesisTopicCoadvisor.teacher_id == teacher_id
                    )
                ),
            )
        )
    if degree_id is not None:
        conditions.append(
            ThesisTopic.id.in_(
                select(ThesisTopicDegree.topic_id).where(ThesisTopicDegree.degree_id == degree_id)
            )
        )
    if status is not None:
        conditions.append(ThesisTopic.status == status.value)
    elif assigned is True:
        conditions.append(ThesisTopic.status == ThesisTopicStatus.ASSIGNED.value)
    elif assigned is False:
        conditions.append(ThesisTopic.status != ThesisTopicStatus.ASSIGNED.value)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                ThesisTopic.title.ilike(pattern),
                ThesisTopic.abstract.ilike(pattern),
                _owner_search_condition(pattern),
            )
        )
    total = session.scalar(select(func.count()).select_from(ThesisTopic).where(*conditions)) or 0
    rows = list(
        session.scalars(
            select(ThesisTopic)
            .where(*conditions)
            .order_by(ThesisTopic.updated_at.desc(), ThesisTopic.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def topic_status_counts(
    session: Session,
    *,
    teacher_id: str | None,
    degree_id: str | None,
) -> dict[str, int]:
    conditions: list[Any] = []
    if teacher_id is not None:
        conditions.append(
            or_(
                ThesisTopic.owner_teacher_id == teacher_id,
                ThesisTopic.id.in_(
                    select(ThesisTopicCoadvisor.topic_id).where(
                        ThesisTopicCoadvisor.teacher_id == teacher_id
                    )
                ),
            )
        )
    if degree_id is not None:
        conditions.append(
            ThesisTopic.id.in_(
                select(ThesisTopicDegree.topic_id).where(ThesisTopicDegree.degree_id == degree_id)
            )
        )
    rows = session.execute(
        select(ThesisTopic.status, func.count()).where(*conditions).group_by(ThesisTopic.status)
    ).all()
    return {str(status): int(count) for status, count in rows}


def _overview_topic_base_conditions(
    *,
    statuses: list[ThesisTopicStatus],
    degree_ids: frozenset[str] | None,
) -> list[Any]:
    conditions: list[Any] = [ThesisTopic.status.in_([status.value for status in statuses])]
    if degree_ids is not None:
        if degree_ids:
            conditions.append(
                ThesisTopic.id.in_(
                    select(ThesisTopicDegree.topic_id).where(
                        ThesisTopicDegree.degree_id.in_(degree_ids)
                    )
                )
            )
        else:
            conditions.append(false())
    # A topic with a current thesis belongs in the Theses tab, not Open topics.
    from backend.modules.theses.models import Thesis

    conditions.append(
        ~ThesisTopic.id.in_(
            select(Thesis.source_topic_id).where(Thesis.status != ThesisStatus.CANCELLED.value)
        )
    )
    return conditions


def list_overview_topics(
    session: Session,
    *,
    statuses: list[ThesisTopicStatus],
    search: str | None,
    degree_code: str | None = None,
    confidentiality: str | None = None,
    degree_ids: frozenset[str] | None = None,
    limit: int,
    offset: int,
) -> tuple[list[ThesisTopic], int]:
    """List topics for the read-only TFE overview.

    ``degree_ids`` contains exact coordinator scopes. A double-degree scope is
    the double-degree ID; base-degree scopes do not imply access to a double
    degree. ``None`` means all records.
    """

    conditions = _overview_topic_base_conditions(statuses=statuses, degree_ids=degree_ids)
    if degree_code:
        conditions.append(
            ThesisTopic.id.in_(
                select(ThesisTopicDegree.topic_id)
                .join(Degree, Degree.id == ThesisTopicDegree.degree_id)
                .where(Degree.code == degree_code)
            )
        )
    if confidentiality == "NOT_CONFIDENTIAL":
        conditions.append(~ThesisTopic.id.in_(select(ConfidentialityRequest.topic_id)))
    elif confidentiality:
        conditions.append(
            ThesisTopic.id.in_(
                select(ConfidentialityRequest.topic_id).where(
                    ConfidentialityRequest.status == confidentiality
                )
            )
        )
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                ThesisTopic.title.ilike(pattern),
                ThesisTopic.abstract.ilike(pattern),
                _owner_search_condition(pattern),
            )
        )
    total = session.scalar(select(func.count()).select_from(ThesisTopic).where(*conditions)) or 0
    rows = list(
        session.scalars(
            select(ThesisTopic)
            .where(*conditions)
            .order_by(ThesisTopic.updated_at.desc(), ThesisTopic.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def list_overview_topic_degree_codes(
    session: Session,
    *,
    statuses: list[ThesisTopicStatus],
    degree_ids: frozenset[str] | None = None,
) -> list[str]:
    conditions = _overview_topic_base_conditions(statuses=statuses, degree_ids=degree_ids)
    rows = session.scalars(
        select(Degree.code)
        .join(ThesisTopicDegree, ThesisTopicDegree.degree_id == Degree.id)
        .join(ThesisTopic, ThesisTopic.id == ThesisTopicDegree.topic_id)
        .where(*conditions)
        .distinct()
        .order_by(Degree.code)
    ).all()
    return [str(code) for code in rows]


def area_by_id(session: Session, area_id: str) -> KnowledgeArea | None:
    return session.get(KnowledgeArea, area_id)


def external_person_by_id(session: Session, person_id: str) -> ExternalPerson | None:
    return session.get(ExternalPerson, person_id)


def person_name(session: Session, person_id: str) -> str | None:
    person = session.get(Person, person_id)
    return person.display_name if person is not None else None
