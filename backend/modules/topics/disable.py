"""Cascade effects when a degree or one of its base degrees is disabled."""

from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.notifications.templates import (
    REQUEST_CANCELLED_TEMPLATE,
    THESIS_CANCELLED_TEMPLATE,
    TOPIC_RETURNED_TEMPLATE,
)
from backend.modules.notifications.workflow import (
    notify_student,
    notify_teacher,
    person_id_for_user,
)
from backend.modules.registrar.models import RegistrarTask
from backend.modules.theses.models import Thesis, TopicRequest
from backend.modules.topics.models import (
    ConfidentialityRequest,
    ThesisTopic,
    ThesisTopicDegree,
)
from backend.shared.domain import (
    ConfidentialityStatus,
    RegistrarTaskStatus,
    ThesisStatus,
    ThesisTopicStatus,
    TopicRequestStatus,
)
from backend.shared.time import utc_now


def _cancel_pending_requests(
    session: Session,
    *,
    topic_ids: set[str],
    degree_ids: set[str],
    actor_user_id: str | None,
    request_id: str | None,
    ip_address: str | None,
) -> int:
    conditions = [
        TopicRequest.status == TopicRequestStatus.PENDING.value,
        TopicRequest.topic_id.in_(topic_ids),
    ]
    if degree_ids:
        conditions = [
            TopicRequest.status == TopicRequestStatus.PENDING.value,
            or_(
                TopicRequest.topic_id.in_(topic_ids),
                TopicRequest.degree_id.in_(degree_ids),
            ),
        ]
    requests = session.scalars(select(TopicRequest).where(*conditions)).all()
    exclude_person_id = person_id_for_user(session, actor_user_id)
    for request in requests:
        request.status = TopicRequestStatus.CANCELLED.value
        request.updated_at = utc_now()
        record_audit(
            session,
            action="topics.request.degree_disabled",
            entity_type="topic_request",
            entity_id=request.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            ip_address=ip_address,
            before={"status": TopicRequestStatus.PENDING.value},
            after={"status": request.status, "topic_id": request.topic_id},
        )
        topic = session.get(ThesisTopic, request.topic_id)
        if topic is not None:
            notify_student(
                session,
                student_id=request.student_id,
                template=REQUEST_CANCELLED_TEMPLATE,
                variables={"title": topic.title},
                dedupe_key=f"request-cancelled:{request.id}",
                aggregate_type="topic_request",
                aggregate_id=request.id,
                request_id=request_id,
                exclude_person_id=exclude_person_id,
            )
    return len(requests)


def cancel_pending_requests_for_topic(
    session: Session,
    *,
    topic_id: str,
    actor_user_id: str | None,
    request_id: str | None,
    ip_address: str | None,
    reason: str,
) -> int:
    """Cancel pending requests when a topic is disabled or expires."""

    requests = session.scalars(
        select(TopicRequest).where(
            TopicRequest.topic_id == topic_id,
            TopicRequest.status == TopicRequestStatus.PENDING.value,
        )
    ).all()
    topic = session.get(ThesisTopic, topic_id)
    exclude_person_id = person_id_for_user(session, actor_user_id)
    for request in requests:
        request.status = TopicRequestStatus.CANCELLED.value
        request.updated_at = utc_now()
        record_audit(
            session,
            action="topics.request.cancelled",
            entity_type="topic_request",
            entity_id=request.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            ip_address=ip_address,
            before={"status": TopicRequestStatus.PENDING.value},
            after={"status": request.status, "reason": reason},
        )
        if topic is not None:
            notify_student(
                session,
                student_id=request.student_id,
                template=REQUEST_CANCELLED_TEMPLATE,
                variables={"title": topic.title},
                dedupe_key=f"request-cancelled:{request.id}",
                aggregate_type="topic_request",
                aggregate_id=request.id,
                request_id=request_id,
                exclude_person_id=exclude_person_id,
            )
    return len(requests)


def _cancel_accepted_request(
    session: Session,
    *,
    topic_id: str,
    actor_user_id: str | None,
    request_id: str | None,
    ip_address: str | None,
) -> int:
    requests = session.scalars(
        select(TopicRequest).where(
            TopicRequest.topic_id == topic_id,
            TopicRequest.status == TopicRequestStatus.ACCEPTED.value,
        )
    ).all()
    for request in requests:
        request.status = TopicRequestStatus.CANCELLED.value
        request.updated_at = utc_now()
        record_audit(
            session,
            action="topics.request.degree_disabled",
            entity_type="topic_request",
            entity_id=request.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            ip_address=ip_address,
            before={"status": TopicRequestStatus.ACCEPTED.value},
            after={"status": request.status, "topic_id": topic_id},
        )
    return len(requests)


def _cancel_pending_tasks(
    session: Session,
    *,
    thesis_id: str,
    actor_user_id: str | None,
    request_id: str | None,
    ip_address: str | None,
) -> int:
    tasks = session.scalars(
        select(RegistrarTask).where(
            RegistrarTask.thesis_id == thesis_id,
            RegistrarTask.status.in_(
                [RegistrarTaskStatus.PENDING.value, RegistrarTaskStatus.CLAIMED.value]
            ),
        )
    ).all()
    for task in tasks:
        before = task.status
        task.status = RegistrarTaskStatus.CANCELLED.value
        task.updated_at = utc_now()
        record_audit(
            session,
            action="registrar.task.degree_disabled",
            entity_type="registrar_task",
            entity_id=task.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            ip_address=ip_address,
            before={"status": before},
            after={"status": task.status, "thesis_id": thesis_id},
        )
    return len(tasks)


def apply_degree_disable(
    session: Session,
    *,
    degree_ids: set[str],
    actor_user_id: str | None,
    request_id: str | None,
    ip_address: str | None,
) -> dict[str, int]:
    """Cancel non-inscribed work and return affected topics to draft."""

    if not degree_ids:
        return {"topics": 0, "theses": 0, "requests": 0, "tasks": 0}
    now = utc_now()
    affected_topics = list(
        session.scalars(
            select(ThesisTopic).where(
                ThesisTopic.id.in_(
                    select(ThesisTopicDegree.topic_id).where(
                        ThesisTopicDegree.degree_id.in_(degree_ids)
                    )
                )
            )
        ).all()
    )
    affected_topic_ids = {topic.id for topic in affected_topics}
    theses = list(
        session.scalars(
            select(Thesis).where(
                or_(
                    Thesis.degree_id.in_(degree_ids),
                    Thesis.source_topic_id.in_(affected_topic_ids),
                )
            )
        ).all()
    )

    topics_to_draft = set(affected_topic_ids)
    exclude_person_id = person_id_for_user(session, actor_user_id)
    canceled_theses = 0
    canceled_tasks = 0
    canceled_requests = 0
    for thesis in theses:
        if thesis.status == ThesisStatus.INSCRIBED.value:
            topics_to_draft.discard(thesis.source_topic_id)
            continue
        if thesis.status == ThesisStatus.CANCELLED.value:
            continue
        if thesis.status != ThesisStatus.CANCELLED.value:
            before = thesis.status
            thesis.status = ThesisStatus.CANCELLED.value
            thesis.updated_at = now
            record_audit(
                session,
                action="theses.thesis.degree_disabled",
                entity_type="thesis",
                entity_id=thesis.id,
                actor_user_id=actor_user_id,
                request_id=request_id,
                ip_address=ip_address,
                before={"status": before},
                after={"status": thesis.status, "source_topic_id": thesis.source_topic_id},
            )
            source_topic = session.get(ThesisTopic, thesis.source_topic_id)
            notify_student(
                session,
                student_id=thesis.student_id,
                template=THESIS_CANCELLED_TEMPLATE,
                variables={"title": thesis.title},
                dedupe_key=f"thesis-cancelled:{thesis.id}:student",
                aggregate_type="thesis",
                aggregate_id=thesis.id,
                request_id=request_id,
                exclude_person_id=exclude_person_id,
            )
            if source_topic is not None:
                notify_teacher(
                    session,
                    teacher_id=source_topic.owner_teacher_id,
                    template=THESIS_CANCELLED_TEMPLATE,
                    variables={"title": thesis.title},
                    dedupe_key=f"thesis-cancelled:{thesis.id}:approver",
                    aggregate_type="thesis",
                    aggregate_id=thesis.id,
                    request_id=request_id,
                    exclude_person_id=exclude_person_id,
                )
            canceled_theses += 1
        topics_to_draft.add(thesis.source_topic_id)
        canceled_tasks += _cancel_pending_tasks(
            session,
            thesis_id=thesis.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            ip_address=ip_address,
        )
        canceled_requests += _cancel_accepted_request(
            session,
            topic_id=thesis.source_topic_id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            ip_address=ip_address,
        )

    for topic_id in topics_to_draft:
        topic = session.get(ThesisTopic, topic_id)
        if topic is None:
            continue
        before = topic.status
        if topic.status != ThesisTopicStatus.DRAFT.value:
            topic.status = ThesisTopicStatus.DRAFT.value
            topic.updated_at = now
            record_audit(
                session,
                action="topics.topic.degree_disabled",
                entity_type="thesis_topic",
                entity_id=topic.id,
                actor_user_id=actor_user_id,
                request_id=request_id,
                ip_address=ip_address,
                before={"status": before},
                after={"status": topic.status},
            )
            notify_teacher(
                session,
                teacher_id=topic.owner_teacher_id,
                template=TOPIC_RETURNED_TEMPLATE,
                variables={"title": topic.title},
                dedupe_key=f"topic-degree-disabled:{topic.id}:{topic.version}",
                aggregate_type="thesis_topic",
                aggregate_id=topic.id,
                request_id=request_id,
                exclude_person_id=exclude_person_id,
            )
        confidentiality = session.scalar(
            select(ConfidentialityRequest).where(ConfidentialityRequest.topic_id == topic.id)
        )
        if confidentiality is not None and confidentiality.status in {
            ConfidentialityStatus.PENDING.value,
            ConfidentialityStatus.APPROVED.value,
        }:
            confidentiality.status = ConfidentialityStatus.WITHDRAWN.value
            confidentiality.updated_at = now
    canceled_requests += _cancel_pending_requests(
        session,
        topic_ids=topics_to_draft,
        degree_ids=degree_ids,
        actor_user_id=actor_user_id,
        request_id=request_id,
        ip_address=ip_address,
    )
    session.flush()
    return {
        "topics": len(topics_to_draft),
        "theses": canceled_theses,
        "requests": canceled_requests,
        "tasks": canceled_tasks,
    }
