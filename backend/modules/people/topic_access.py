"""Clerk-controlled gate on creating new student topic requests."""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend.modules.people import repository
from backend.modules.people.models import StudentTopicRequestAccess
from backend.platform.problems import forbidden
from backend.shared.domain import TopicRequestAccessStatus


def is_topic_request_blocked(session: Session, student_id: str) -> bool:
    """Return whether the student is blocked from creating a topic request."""

    access = repository.get_student_topic_request_access(session, student_id)
    return access is not None and access.status == TopicRequestAccessStatus.BLOCKED.value


def require_topic_request_access(
    session: Session,
    *,
    student_id: str,
    office: str = "Registrar's Office",
) -> None:
    """Fail closed when the student's topic-request access is blocked."""

    if not is_topic_request_blocked(session, student_id):
        return
    raise forbidden(f"The student is not allowed to request a topic. Contact the {office}.")


def ensure_student_topic_request_access(
    session: Session,
    *,
    student_id: str,
    actor_id: str | None = None,
    reason: str = "Initial topic-request access.",
) -> StudentTopicRequestAccess:
    """Create the default allowed access row when a profile is created directly."""

    access = repository.get_student_topic_request_access(session, student_id)
    if access is not None:
        return access
    access = StudentTopicRequestAccess(
        student_id=student_id,
        status=TopicRequestAccessStatus.ALLOWED.value,
        reason=reason,
        created_by=actor_id,
        updated_by=actor_id,
    )
    session.add(access)
    return access
