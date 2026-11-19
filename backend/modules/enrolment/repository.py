"""Persistence helpers for eligibility, attempts, and term outcomes."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.modules.enrolment.models import (
    ACTIVE_ATTEMPT_STATUSES,
    EligibilityDecision,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.people.models import Student
from backend.modules.reference.models import AcademicYear, DefenceCall, Term
from backend.modules.theses.models import Thesis
from backend.shared.domain import (
    DefenceCallKind,
    EligibilitySource,
    RecordStatus,
    ThesisStatus,
)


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


def get_active_attempt_for_student(
    session: Session,
    student_id: str,
) -> ThesisAttempt | None:
    return session.scalar(
        select(ThesisAttempt)
        .where(
            ThesisAttempt.student_id == student_id,
            ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
        )
        .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
        .limit(1)
    )


def get_current_official_decision_for_student(
    session: Session,
    student_id: str,
) -> EligibilityDecision | None:
    return session.scalar(
        select(EligibilityDecision)
        .where(
            EligibilityDecision.student_id == student_id,
            EligibilityDecision.superseded_by_id.is_(None),
            EligibilityDecision.source == EligibilitySource.REGISTRAR_RESULT.value,
            EligibilityDecision.student_visible.is_(True),
        )
        .order_by(
            EligibilityDecision.decided_at.desc(),
            EligibilityDecision.id.desc(),
        )
        .limit(1)
    )


def get_latest_inscribed_thesis(
    session: Session,
    student_id: str,
) -> Thesis | None:
    return session.scalar(
        select(Thesis)
        .where(
            Thesis.student_id == student_id,
            Thesis.status == ThesisStatus.INSCRIBED.value,
        )
        .order_by(Thesis.created_at.desc(), Thesis.id.desc())
        .limit(1)
    )


def list_terms_with_open_or_upcoming_window(
    session: Session,
    *,
    now: datetime,
) -> list[Term]:
    return list(
        session.scalars(
            select(Term)
            .join(AcademicYear, AcademicYear.id == Term.academic_year_id)
            .where(
                Term.status == RecordStatus.ACTIVE.value,
                AcademicYear.status == RecordStatus.ACTIVE.value,
                Term.enrolment_closes_at >= now,
            )
            .order_by(Term.enrolment_opens_at, Term.starts_on, Term.id)
        ).all()
    )


def get_academic_year(session: Session, year_id: str) -> AcademicYear | None:
    return session.get(AcademicYear, year_id)


def list_calls_for_term(session: Session, term_id: str) -> list[DefenceCall]:
    return list(
        session.scalars(
            select(DefenceCall)
            .where(
                DefenceCall.term_id == term_id,
                DefenceCall.status == RecordStatus.ACTIVE.value,
            )
            .order_by(DefenceCall.enrolment_opens_at, DefenceCall.id)
        ).all()
    )


def get_student_attempt_for_call(
    session: Session,
    *,
    student_id: str,
    term_id: str,
    call_id: str,
) -> ThesisAttempt | None:
    return session.scalar(
        select(ThesisAttempt)
        .where(
            ThesisAttempt.student_id == student_id,
            ThesisAttempt.term_id == term_id,
            ThesisAttempt.call_id == call_id,
        )
        .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
        .limit(1)
    )


def get_ordinary_attempt_for_student(
    session: Session,
    *,
    student_id: str,
    term_id: str,
) -> ThesisAttempt | None:
    return session.scalar(
        select(ThesisAttempt)
        .join(DefenceCall, DefenceCall.id == ThesisAttempt.call_id)
        .where(
            ThesisAttempt.student_id == student_id,
            ThesisAttempt.term_id == term_id,
            DefenceCall.kind == DefenceCallKind.ORDINARY.value,
        )
        .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
        .limit(1)
    )


def get_student(session: Session, student_id: str) -> Student | None:
    return session.get(Student, student_id)
