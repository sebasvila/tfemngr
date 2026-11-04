"""Topic inactivity expiry based on completed academic terms."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.modules.admin.repository import topic_inactivity_terms
from backend.modules.audit.service import record_audit
from backend.modules.notifications.templates import TOPIC_RETURNED_TEMPLATE
from backend.modules.notifications.workflow import notify_teacher
from backend.modules.reference.models import Term
from backend.modules.theses.models import TopicRequest
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import RecordStatus, ThesisTopicStatus, TopicRequestStatus
from backend.shared.time import as_utc, utc_now


def _completed_terms_without_interest(
    session: Session,
    *,
    since: datetime,
    today: date,
) -> int:
    return (
        session.scalar(
            select(func.count())
            .select_from(Term)
            .where(
                Term.status == RecordStatus.ACTIVE.value,
                Term.starts_on > as_utc(since).date(),
                Term.ends_on < today,
            )
        )
        or 0
    )


def expire_inactive_topics(
    database: Database,
    *,
    now: datetime | None = None,
) -> int:
    """Return inactive OPEN topics to DRAFT and return the affected count."""

    current = as_utc(now or utc_now())
    expired = 0
    with database.write_session() as session:
        threshold = topic_inactivity_terms(session)
        topics = session.scalars(
            select(ThesisTopic)
            .where(
                ThesisTopic.status == ThesisTopicStatus.OPEN.value,
                ThesisTopic.last_interest_at.is_not(None),
            )
            .order_by(ThesisTopic.created_at, ThesisTopic.id)
        ).all()
        for topic in topics:
            pending = session.scalar(
                select(func.count())
                .select_from(TopicRequest)
                .where(
                    TopicRequest.topic_id == topic.id,
                    TopicRequest.status == TopicRequestStatus.PENDING.value,
                )
            )
            if pending:
                continue
            if topic.last_interest_at is None:
                continue
            completed = _completed_terms_without_interest(
                session,
                since=topic.last_interest_at,
                today=current.date(),
            )
            if completed < threshold:
                continue
            before = {"status": topic.status}
            topic.status = ThesisTopicStatus.DRAFT.value
            topic.updated_at = current
            session.flush()
            record_audit(
                session,
                action="topics.topic.inactivity_expired",
                entity_type="thesis_topic",
                entity_id=topic.id,
                request_id=None,
                after={
                    **before,
                    "status": topic.status,
                    "completed_terms": completed,
                    "threshold": threshold,
                    "last_interest_at": as_utc(topic.last_interest_at).isoformat(),
                },
            )
            notify_teacher(
                session,
                teacher_id=topic.owner_teacher_id,
                template=TOPIC_RETURNED_TEMPLATE,
                variables={"title": topic.title},
                dedupe_key=f"topic-inactivity:{topic.id}:{as_utc(topic.last_interest_at).isoformat()}",
                aggregate_type="thesis_topic",
                aggregate_id=topic.id,
                request_id=None,
            )
            expired += 1
    return expired
