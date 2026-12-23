"""Persistence helpers for registrar tasks and events."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import AcademicYear
from backend.modules.registrar.models import (
    RegistrarEvent,
    RegistrarTask,
    RegistrarTaskItem,
)
from backend.modules.theses.models import (
    Thesis,
    ThesisDegree,
    ThesisSupervisor,
)
from backend.modules.topics.models import ConfidentialityRequest
from backend.shared.domain import (
    ConfidentialityStatus,
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisDegreeKind,
    ThesisModality,
    ThesisSupervisorRole,
)


def get_task(session: Session, task_id: str) -> RegistrarTask | None:
    return session.get(RegistrarTask, task_id)


def get_task_by_dedupe_key(session: Session, dedupe_key: str) -> RegistrarTask | None:
    return session.scalar(select(RegistrarTask).where(RegistrarTask.dedupe_key == dedupe_key))


def get_task_item(session: Session, item_id: str) -> RegistrarTaskItem | None:
    return session.get(RegistrarTaskItem, item_id)


def get_task_item_by_reference(
    session: Session,
    *,
    task_id: str,
    external_reference: str,
) -> RegistrarTaskItem | None:
    return session.scalar(
        select(RegistrarTaskItem).where(
            RegistrarTaskItem.task_id == task_id,
            RegistrarTaskItem.external_reference == external_reference,
        )
    )


def list_items_for_task(session: Session, task_id: str) -> list[RegistrarTaskItem]:
    return list(
        session.scalars(
            select(RegistrarTaskItem)
            .where(RegistrarTaskItem.task_id == task_id)
            .order_by(RegistrarTaskItem.created_at, RegistrarTaskItem.id)
        ).all()
    )


def pending_task_for_thesis(session: Session, thesis_id: str) -> RegistrarTask | None:
    return session.scalar(
        select(RegistrarTask).where(
            RegistrarTask.thesis_id == thesis_id,
            RegistrarTask.status.in_(
                [RegistrarTaskStatus.PENDING.value, RegistrarTaskStatus.CLAIMED.value]
            ),
        )
    )


def get_event(session: Session, event_id: str) -> RegistrarEvent | None:
    return session.get(RegistrarEvent, event_id)


def get_event_by_dedupe_key(
    session: Session,
    dedupe_key: str,
) -> RegistrarEvent | None:
    return session.scalar(select(RegistrarEvent).where(RegistrarEvent.dedupe_key == dedupe_key))


def get_event_for_task(session: Session, task_id: str) -> RegistrarEvent | None:
    return session.scalar(
        select(RegistrarEvent)
        .where(RegistrarEvent.task_id == task_id)
        .order_by(RegistrarEvent.created_at, RegistrarEvent.id)
        .limit(1)
    )


def list_events_for_task(session: Session, task_id: str) -> list[RegistrarEvent]:
    return list(
        session.scalars(
            select(RegistrarEvent)
            .where(RegistrarEvent.task_id == task_id)
            .order_by(RegistrarEvent.created_at, RegistrarEvent.id)
        ).all()
    )


def latest_rejection_for_thesis(
    session: Session,
    thesis_id: str,
) -> RegistrarEvent | None:
    """Return the latest registrar rejection recorded for a thesis."""

    return session.scalar(
        select(RegistrarEvent)
        .where(
            RegistrarEvent.thesis_id == thesis_id,
            RegistrarEvent.event_type == RegistrarEventType.THESIS_INSCRIPTION_REJECTED.value,
        )
        .order_by(RegistrarEvent.created_at.desc(), RegistrarEvent.id.desc())
        .limit(1)
    )


def latest_confirmation_for_thesis(
    session: Session,
    thesis_id: str,
) -> RegistrarEvent | None:
    """Return the latest registrar confirmation recorded for a thesis."""

    return session.scalar(
        select(RegistrarEvent)
        .where(
            RegistrarEvent.thesis_id == thesis_id,
            RegistrarEvent.event_type == RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
        )
        .order_by(RegistrarEvent.created_at.desc(), RegistrarEvent.id.desc())
        .limit(1)
    )


def latest_confirmation_and_rejection_for_thesis(
    session: Session,
    thesis_id: str,
) -> tuple[RegistrarEvent | None, RegistrarEvent | None]:
    """Load the latest confirmation and rejection events for one thesis."""

    rows = session.scalars(
        select(RegistrarEvent)
        .where(
            RegistrarEvent.thesis_id == thesis_id,
            RegistrarEvent.event_type.in_(
                (
                    RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
                    RegistrarEventType.THESIS_INSCRIPTION_REJECTED.value,
                )
            ),
        )
        .order_by(RegistrarEvent.created_at.desc(), RegistrarEvent.id.desc())
    ).all()
    confirmation = next(
        (
            row
            for row in rows
            if row.event_type == RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value
        ),
        None,
    )
    rejection = next(
        (
            row
            for row in rows
            if row.event_type == RegistrarEventType.THESIS_INSCRIPTION_REJECTED.value
        ),
        None,
    )
    return confirmation, rejection


def _latest_events_for_theses(
    session: Session,
    thesis_ids: list[str],
    event_type: RegistrarEventType,
) -> dict[str, RegistrarEvent]:
    unique_ids = list(dict.fromkeys(thesis_ids))
    if not unique_ids:
        return {}
    rows = session.scalars(
        select(RegistrarEvent)
        .where(
            RegistrarEvent.thesis_id.in_(unique_ids),
            RegistrarEvent.event_type == event_type.value,
        )
        .order_by(
            RegistrarEvent.thesis_id,
            RegistrarEvent.created_at.desc(),
            RegistrarEvent.id.desc(),
        )
    ).all()
    latest: dict[str, RegistrarEvent] = {}
    for event in rows:
        if event.thesis_id is None:
            continue
        latest.setdefault(event.thesis_id, event)
    return latest


def latest_confirmations_for_theses(
    session: Session,
    thesis_ids: list[str],
) -> dict[str, RegistrarEvent]:
    """Load the latest confirmation for several theses in one query."""

    return _latest_events_for_theses(
        session,
        thesis_ids,
        RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED,
    )


def latest_rejections_for_theses(
    session: Session,
    thesis_ids: list[str],
) -> dict[str, RegistrarEvent]:
    """Load the latest rejection for several theses in one query."""

    return _latest_events_for_theses(
        session,
        thesis_ids,
        RegistrarEventType.THESIS_INSCRIPTION_REJECTED,
    )


def list_tasks(
    session: Session,
    *,
    status: RegistrarTaskStatus | None,
    task_type: RegistrarTaskType | None,
    limit: int,
    offset: int,
) -> tuple[list[RegistrarTask], int]:
    conditions: list[Any] = []
    if status is not None:
        conditions.append(RegistrarTask.status == status.value)
    if task_type is not None:
        conditions.append(RegistrarTask.task_type == task_type.value)
    total = session.scalar(select(func.count()).select_from(RegistrarTask).where(*conditions)) or 0
    rows = list(
        session.scalars(
            select(RegistrarTask)
            .where(*conditions)
            .order_by(RegistrarTask.created_at.desc(), RegistrarTask.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def get_thesis(session: Session, thesis_id: str) -> Thesis | None:
    return session.get(Thesis, thesis_id)


def thesis_supervisors(session: Session, thesis_id: str) -> list[ThesisSupervisor]:
    return list(
        session.scalars(
            select(ThesisSupervisor).where(ThesisSupervisor.thesis_id == thesis_id)
        ).all()
    )


def get_student(session: Session, student_id: str) -> Student | None:
    return session.get(Student, student_id)


def get_academic_year(session: Session, academic_year_id: str) -> AcademicYear | None:
    return session.get(AcademicYear, academic_year_id)


def current_academic_year(session: Session, today: date) -> AcademicYear | None:
    return session.scalar(
        select(AcademicYear)
        .where(
            AcademicYear.status == "ACTIVE",
            AcademicYear.starts_on <= today,
            AcademicYear.ends_on >= today,
        )
        .order_by(AcademicYear.starts_on.desc(), AcademicYear.code)
    )


def thesis_degree_code(session: Session, thesis_id: str) -> str | None:
    return session.scalar(
        select(ThesisDegree.code)
        .where(
            ThesisDegree.thesis_id == thesis_id,
            ThesisDegree.kind == ThesisDegreeKind.PRIMARY.value,
        )
        .order_by(ThesisDegree.code)
        .limit(1)
    )


def thesis_approver_name(session: Session, thesis: Thesis) -> str:
    role = (
        ThesisSupervisorRole.ADVISOR.value
        if thesis.modality == ThesisModality.A.value
        else ThesisSupervisorRole.TUTOR.value
    )
    supervisor = session.scalar(
        select(ThesisSupervisor).where(
            ThesisSupervisor.thesis_id == thesis.id,
            ThesisSupervisor.role == role,
        )
    )
    if supervisor is None or supervisor.teacher_id is None:
        return ""
    teacher = session.get(Teacher, supervisor.teacher_id)
    return teacher.person.display_name if teacher is not None else ""


def thesis_confidentiality_status(
    session: Session,
    thesis: Thesis,
) -> ConfidentialityStatus | None:
    request = session.scalar(
        select(ConfidentialityRequest).where(
            ConfidentialityRequest.topic_id == thesis.source_topic_id,
            ConfidentialityRequest.status == ConfidentialityStatus.APPROVED.value,
        )
    )
    if request is None:
        return None
    return ConfidentialityStatus(request.status)
