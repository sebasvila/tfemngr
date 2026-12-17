"""Persistence helpers for topic requests and theses."""

from __future__ import annotations

from typing import Any

from sqlalchemy import false, func, or_, select
from sqlalchemy.orm import Session

from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import Degree, KnowledgeArea
from backend.modules.theses.models import (
    Thesis,
    ThesisAgreement,
    ThesisDegree,
    ThesisSupervisor,
    TopicRequest,
)
from backend.modules.topics.models import ThesisTopic
from backend.shared.domain import (
    ThesisStatus,
    ThesisTopicStatus,
    TopicRequestClosedReason,
    TopicRequestStatus,
)


def student_for_person(session: Session, person_id: str) -> Student | None:
    return session.scalar(select(Student).where(Student.person_id == person_id))


def get_topic(session: Session, topic_id: str) -> ThesisTopic | None:
    return session.get(ThesisTopic, topic_id)


def get_request(session: Session, request_id: str) -> TopicRequest | None:
    return session.get(TopicRequest, request_id)


def get_thesis(session: Session, thesis_id: str) -> Thesis | None:
    return session.get(Thesis, thesis_id)


def list_requests(
    session: Session,
    *,
    topic_id: str | None,
    topic_ids: list[str] | None = None,
    student_id: str | None,
    status: TopicRequestStatus | None,
    topic_status: ThesisTopicStatus | None = None,
    active_only: bool = False,
    limit: int,
    offset: int,
) -> tuple[list[TopicRequest], int]:
    conditions: list[Any] = []
    if topic_id is not None:
        conditions.append(TopicRequest.topic_id == topic_id)
    if topic_ids is not None:
        conditions.append(TopicRequest.topic_id.in_(topic_ids))
    if student_id is not None:
        conditions.append(TopicRequest.student_id == student_id)
    if status is not None:
        conditions.append(TopicRequest.status == status.value)
    elif active_only:
        conditions.append(
            TopicRequest.status.in_(
                [TopicRequestStatus.PENDING.value, TopicRequestStatus.ACCEPTED.value]
            )
        )
    if topic_status is not None:
        conditions.append(
            TopicRequest.topic_id.in_(
                select(ThesisTopic.id).where(ThesisTopic.status == topic_status.value)
            )
        )
    total = session.scalar(select(func.count()).select_from(TopicRequest).where(*conditions)) or 0
    rows = list(
        session.scalars(
            select(TopicRequest)
            .where(*conditions)
            .order_by(TopicRequest.created_at.desc(), TopicRequest.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def thesis_degrees(session: Session, thesis_id: str) -> list[ThesisDegree]:
    return list(
        session.scalars(
            select(ThesisDegree)
            .where(ThesisDegree.thesis_id == thesis_id)
            .order_by(ThesisDegree.kind, ThesisDegree.code)
        ).all()
    )


def thesis_supervisors(session: Session, thesis_id: str) -> list[ThesisSupervisor]:
    return list(
        session.scalars(
            select(ThesisSupervisor)
            .where(ThesisSupervisor.thesis_id == thesis_id)
            .order_by(ThesisSupervisor.role)
        ).all()
    )


def thesis_degrees_for_theses(
    session: Session,
    thesis_ids: list[str],
) -> dict[str, list[ThesisDegree]]:
    """Load degree snapshots for several theses in one query."""

    unique_ids = list(dict.fromkeys(thesis_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(
        select(ThesisDegree)
        .where(ThesisDegree.thesis_id.in_(unique_ids))
        .order_by(ThesisDegree.thesis_id, ThesisDegree.kind, ThesisDegree.code)
    ).all()
    grouped: dict[str, list[ThesisDegree]] = {}
    for row in rows:
        grouped.setdefault(row.thesis_id, []).append(row)
    return grouped


def thesis_supervisors_for_theses(
    session: Session,
    thesis_ids: list[str],
) -> dict[str, list[ThesisSupervisor]]:
    """Load supervisor snapshots for several theses in one query."""

    unique_ids = list(dict.fromkeys(thesis_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(
        select(ThesisSupervisor)
        .where(ThesisSupervisor.thesis_id.in_(unique_ids))
        .order_by(ThesisSupervisor.thesis_id, ThesisSupervisor.role)
    ).all()
    grouped: dict[str, list[ThesisSupervisor]] = {}
    for row in rows:
        grouped.setdefault(row.thesis_id, []).append(row)
    return grouped


def request_for_student_topic(
    session: Session,
    student_id: str,
    topic_id: str,
) -> TopicRequest | None:
    return session.scalar(
        select(TopicRequest).where(
            TopicRequest.student_id == student_id,
            TopicRequest.topic_id == topic_id,
        )
    )


def active_request_for_student(
    session: Session,
    student_id: str,
) -> TopicRequest | None:
    return session.scalar(
        select(TopicRequest)
        .where(
            TopicRequest.student_id == student_id,
            TopicRequest.status.in_(
                [TopicRequestStatus.PENDING.value, TopicRequestStatus.ACCEPTED.value]
            ),
        )
        .order_by(TopicRequest.created_at.desc(), TopicRequest.id)
        .limit(1)
    )


def current_thesis_for_student(session: Session, student_id: str) -> Thesis | None:
    """Return the student's live thesis, including a rejected tombstone."""

    return session.scalar(
        select(Thesis)
        .where(
            Thesis.student_id == student_id,
            Thesis.status != ThesisStatus.CANCELLED.value,
        )
        .order_by(Thesis.created_at.desc(), Thesis.id.desc())
        .limit(1)
    )


def pending_requests_for_topic(
    session: Session,
    topic_id: str,
) -> list[TopicRequest]:
    return list(
        session.scalars(
            select(TopicRequest).where(
                TopicRequest.topic_id == topic_id,
                TopicRequest.status == TopicRequestStatus.PENDING.value,
            )
        ).all()
    )


def assigned_other_closed_requests_for_topic(
    session: Session,
    topic_id: str,
) -> list[TopicRequest]:
    return list(
        session.scalars(
            select(TopicRequest).where(
                TopicRequest.topic_id == topic_id,
                TopicRequest.status == TopicRequestStatus.CANCELLED.value,
                TopicRequest.closed_reason == TopicRequestClosedReason.TOPIC_ASSIGNED_OTHER.value,
            )
        ).all()
    )


def latest_thesis_for_topic(
    session: Session,
    topic_id: str,
) -> Thesis | None:
    """Return the topic's most recent thesis, including cancelled tombstones."""

    return session.scalar(
        select(Thesis)
        .where(Thesis.source_topic_id == topic_id)
        .order_by(Thesis.created_at.desc(), Thesis.id.desc())
        .limit(1)
    )


def latest_theses_for_topics(
    session: Session,
    topic_ids: list[str],
) -> dict[str, Thesis]:
    """Load the latest thesis, including cancelled tombstones, for several topics."""

    unique_ids = list(dict.fromkeys(topic_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(
        select(Thesis)
        .where(Thesis.source_topic_id.in_(unique_ids))
        .order_by(
            Thesis.source_topic_id,
            Thesis.created_at.desc(),
            Thesis.id.desc(),
        )
    ).all()
    latest: dict[str, Thesis] = {}
    for thesis in rows:
        latest.setdefault(thesis.source_topic_id, thesis)
    return latest


def active_theses_for_topics(
    session: Session,
    topic_ids: list[str],
) -> dict[str, Thesis]:
    """Load the latest non-cancelled thesis for several topics."""

    unique_ids = list(dict.fromkeys(topic_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(
        select(Thesis)
        .where(
            Thesis.source_topic_id.in_(unique_ids),
            Thesis.status != ThesisStatus.CANCELLED.value,
        )
        .order_by(
            Thesis.source_topic_id,
            Thesis.created_at.desc(),
            Thesis.id.desc(),
        )
    ).all()
    active: dict[str, Thesis] = {}
    for thesis in rows:
        active.setdefault(thesis.source_topic_id, thesis)
    return active


def accepted_request_for_topic(
    session: Session,
    topic_id: str,
    student_id: str,
) -> TopicRequest | None:
    return session.scalar(
        select(TopicRequest).where(
            TopicRequest.topic_id == topic_id,
            TopicRequest.student_id == student_id,
            TopicRequest.status == TopicRequestStatus.ACCEPTED.value,
        )
    )


def accepted_request_for_topic_any_student(
    session: Session,
    topic_id: str,
) -> TopicRequest | None:
    return session.scalar(
        select(TopicRequest).where(
            TopicRequest.topic_id == topic_id,
            TopicRequest.status == TopicRequestStatus.ACCEPTED.value,
        )
    )


def accepted_requests_for_topics(
    session: Session,
    topic_ids: list[str],
) -> dict[str, TopicRequest]:
    """Load the accepted request for several topics in one query."""

    unique_ids = list(dict.fromkeys(topic_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(
        select(TopicRequest)
        .where(
            TopicRequest.topic_id.in_(unique_ids),
            TopicRequest.status == TopicRequestStatus.ACCEPTED.value,
        )
        .order_by(TopicRequest.created_at, TopicRequest.id)
    ).all()
    accepted: dict[str, TopicRequest] = {}
    for row in rows:
        accepted.setdefault(row.topic_id, row)
    return accepted


def thesis_ids_for_teacher(session: Session, teacher_id: str) -> list[str]:
    """Theses where the teacher is the topic owner or a supervisor of any role."""

    supervised = select(ThesisSupervisor.thesis_id).where(ThesisSupervisor.teacher_id == teacher_id)
    owned_topics = select(ThesisTopic.id).where(ThesisTopic.owner_teacher_id == teacher_id)
    return list(
        session.scalars(
            select(Thesis.id).where(
                or_(
                    Thesis.id.in_(supervised),
                    Thesis.source_topic_id.in_(owned_topics),
                )
            )
        ).all()
    )


def list_overview_theses(
    session: Session,
    *,
    statuses: list[ThesisStatus],
    teacher_id: str | None = None,
    degree_ids: frozenset[str] | None = None,
    limit: int | None,
    offset: int,
) -> tuple[list[Thesis], int]:
    """List current theses for the oversight and in-progress views.

    ``degree_ids`` contains exact coordinator scopes and matches the thesis's
    primary degree. ``None`` means all records.
    """

    conditions: list[Any] = [Thesis.status.in_([status.value for status in statuses])]
    if teacher_id is not None:
        conditions.append(Thesis.id.in_(thesis_ids_for_teacher(session, teacher_id)))
    if degree_ids is not None:
        if degree_ids:
            conditions.append(Thesis.degree_id.in_(degree_ids))
        else:
            conditions.append(false())
    total = session.scalar(select(func.count()).select_from(Thesis).where(*conditions)) or 0
    statement = select(Thesis).where(*conditions).order_by(Thesis.updated_at.desc(), Thesis.id)
    if limit is not None:
        statement = statement.limit(limit).offset(offset)
    rows = list(session.scalars(statement).all())
    return rows, total


def thesis_for_topic(session: Session, topic_id: str) -> Thesis | None:
    return session.scalar(
        select(Thesis)
        .where(
            Thesis.source_topic_id == topic_id,
            Thesis.status != ThesisStatus.CANCELLED.value,
        )
        .order_by(Thesis.created_at.desc(), Thesis.id)
        .limit(1)
    )


def latest_thesis_for_topic_and_student(
    session: Session,
    topic_id: str,
    student_id: str,
) -> Thesis | None:
    """Return the latest thesis, including cancelled tombstones."""

    return session.scalar(
        select(Thesis)
        .where(
            Thesis.source_topic_id == topic_id,
            Thesis.student_id == student_id,
        )
        .order_by(Thesis.created_at.desc(), Thesis.id.desc())
        .limit(1)
    )


def topic_ids_for_owner(session: Session, owner_teacher_id: str) -> list[str]:
    from backend.modules.topics.models import ThesisTopic

    return list(
        session.scalars(
            select(ThesisTopic.id).where(ThesisTopic.owner_teacher_id == owner_teacher_id)
        ).all()
    )


def agreement_for_thesis(session: Session, thesis_id: str) -> ThesisAgreement | None:
    return session.scalar(select(ThesisAgreement).where(ThesisAgreement.thesis_id == thesis_id))


def agreements_for_theses(
    session: Session,
    thesis_ids: list[str],
) -> dict[str, ThesisAgreement]:
    """Load agreements for several theses in one query."""

    unique_ids = list(dict.fromkeys(thesis_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(
        select(ThesisAgreement).where(ThesisAgreement.thesis_id.in_(unique_ids))
    ).all()
    return {row.thesis_id: row for row in rows}


def degree_by_id(session: Session, degree_id: str) -> Degree | None:
    return session.get(Degree, degree_id)


def student_name(session: Session, student_id: str) -> str:
    student = session.get(Student, student_id)
    return student.person.display_name if student is not None else student_id


def student_short_name(session: Session, student_id: str) -> str:
    student = session.get(Student, student_id)
    return student.person.short_name if student is not None else student_id


def student_has_request_for_topic(
    session: Session,
    *,
    student_id: str,
    topic_id: str,
) -> bool:
    """Return whether the student owns any request for the topic."""

    return (
        session.scalar(
            select(TopicRequest.id)
            .where(
                TopicRequest.student_id == student_id,
                TopicRequest.topic_id == topic_id,
            )
            .limit(1)
        )
        is not None
    )


def student_email(session: Session, student_id: str) -> str:
    student = session.get(Student, student_id)
    return student.person.email if student is not None else ""


def person_name_for_teacher(session: Session, teacher_id: str) -> str:
    teacher = session.get(Teacher, teacher_id)
    return teacher.person.display_name if teacher is not None else teacher_id


def area_by_id(session: Session, area_id: str) -> KnowledgeArea | None:
    return session.get(KnowledgeArea, area_id)
