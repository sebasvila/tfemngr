"""Persistence helpers for eligibility, attempts, and term outcomes."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.modules.enrolment.models import (
    EligibilityDecision,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.reference.models import Term


def get_term(session: Session, term_id: str) -> Term | None:
    return session.get(Term, term_id)


def list_eligibility_decisions(
    session: Session,
    *,
    term_id: str,
    limit: int,
    offset: int,
) -> tuple[list[EligibilityDecision], int]:
    conditions = [EligibilityDecision.term_id == term_id]
    total = (
        session.scalar(select(func.count()).select_from(EligibilityDecision).where(*conditions))
        or 0
    )
    rows = list(
        session.scalars(
            select(EligibilityDecision)
            .where(*conditions)
            .order_by(
                EligibilityDecision.decided_at.desc(),
                EligibilityDecision.id,
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def get_attempt(session: Session, attempt_id: str) -> ThesisAttempt | None:
    return session.get(ThesisAttempt, attempt_id)


def list_attempts_for_thesis(
    session: Session,
    *,
    thesis_id: str,
    limit: int,
    offset: int,
) -> tuple[list[ThesisAttempt], int]:
    conditions = [ThesisAttempt.thesis_id == thesis_id]
    total = session.scalar(select(func.count()).select_from(ThesisAttempt).where(*conditions)) or 0
    rows = list(
        session.scalars(
            select(ThesisAttempt)
            .where(*conditions)
            .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id)
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, total


def get_term_outcome(
    session: Session,
    *,
    thesis_id: str,
    term_id: str,
) -> ThesisTermOutcome | None:
    return session.scalar(
        select(ThesisTermOutcome).where(
            ThesisTermOutcome.thesis_id == thesis_id,
            ThesisTermOutcome.term_id == term_id,
        )
    )
