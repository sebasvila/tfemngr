"""Persistence helpers for committee runs, committees, and service history."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.committees.models import Committee, CommitteeMember, CommitteeRun
from backend.modules.enrolment.models import ACTIVE_ATTEMPT_STATUSES, ThesisAttempt
from backend.modules.people.models import Teacher, TeacherAvailabilityExclusion
from backend.modules.reference.models import AcademicYear, DefenceCall, Term
from backend.shared.domain import CommitteeStatus, RecordStatus, TeacherAvailabilityStatus


def get_run(session: Session, run_id: str) -> CommitteeRun | None:
    return session.get(CommitteeRun, run_id)


def get_committee(session: Session, committee_id: str) -> Committee | None:
    return session.get(Committee, committee_id)


def get_attempt(session: Session, attempt_id: str) -> ThesisAttempt | None:
    return session.get(ThesisAttempt, attempt_id)


def get_term(session: Session, term_id: str) -> Term | None:
    return session.get(Term, term_id)


def get_academic_year(session: Session, year_id: str) -> AcademicYear | None:
    return session.get(AcademicYear, year_id)


def get_previous_academic_year(
    session: Session,
    *,
    starts_on: date,
) -> AcademicYear | None:
    return session.scalar(
        select(AcademicYear)
        .where(AcademicYear.starts_on < starts_on)
        .order_by(AcademicYear.starts_on.desc(), AcademicYear.id.desc())
        .limit(1)
    )


def list_terms_for_years(session: Session, year_ids: set[str]) -> list[Term]:
    if not year_ids:
        return []
    return list(
        session.scalars(
            select(Term)
            .where(Term.academic_year_id.in_(year_ids))
            .order_by(Term.starts_on, Term.sequence, Term.id)
        ).all()
    )


def list_calls_for_terms(session: Session, term_ids: set[str]) -> list[DefenceCall]:
    if not term_ids:
        return []
    return list(
        session.scalars(
            select(DefenceCall)
            .where(
                DefenceCall.term_id.in_(term_ids),
                DefenceCall.status == RecordStatus.ACTIVE.value,
            )
            .order_by(DefenceCall.enrolment_opens_at, DefenceCall.id)
        ).all()
    )


def list_active_teachers(session: Session) -> list[Teacher]:
    return list(
        session.scalars(
            select(Teacher).where(Teacher.status == RecordStatus.ACTIVE.value).order_by(Teacher.id)
        ).all()
    )


def list_active_exclusions(
    session: Session,
    *,
    teacher_ids: set[str],
    term_ids: set[str],
) -> list[TeacherAvailabilityExclusion]:
    if not teacher_ids or not term_ids:
        return []
    return list(
        session.scalars(
            select(TeacherAvailabilityExclusion)
            .where(
                TeacherAvailabilityExclusion.teacher_id.in_(teacher_ids),
                TeacherAvailabilityExclusion.term_id.in_(term_ids),
                TeacherAvailabilityExclusion.status == TeacherAvailabilityStatus.ACTIVE.value,
            )
            .order_by(TeacherAvailabilityExclusion.id)
        ).all()
    )


def list_active_service_rows(
    session: Session,
    *,
    year_ids: set[str],
) -> list[tuple[CommitteeMember, Committee, ThesisAttempt, Term, DefenceCall]]:
    if not year_ids:
        return []
    rows = session.execute(
        select(CommitteeMember, Committee, ThesisAttempt, Term, DefenceCall)
        .join(Committee, Committee.id == CommitteeMember.committee_id)
        .join(ThesisAttempt, ThesisAttempt.id == Committee.attempt_id)
        .join(Term, Term.id == ThesisAttempt.term_id)
        .join(DefenceCall, DefenceCall.id == ThesisAttempt.call_id)
        .where(
            Committee.status == CommitteeStatus.ACTIVE.value,
            ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
            Term.academic_year_id.in_(year_ids),
        )
        .order_by(Term.starts_on, DefenceCall.enrolment_opens_at, Committee.id)
    ).all()
    return [
        (member, committee, attempt, term, call) for member, committee, attempt, term, call in rows
    ]


def list_committees_for_run(session: Session, run_id: str) -> list[Committee]:
    return list(
        session.scalars(
            select(Committee)
            .where(Committee.run_id == run_id)
            .order_by(Committee.created_at, Committee.id)
        ).all()
    )


def list_members(session: Session, committee_id: str) -> list[CommitteeMember]:
    return list(
        session.scalars(
            select(CommitteeMember)
            .where(CommitteeMember.committee_id == committee_id)
            .order_by(CommitteeMember.role)
        ).all()
    )


def committee_member_for_teacher(
    session: Session,
    *,
    committee_id: str,
    teacher_id: str,
) -> CommitteeMember | None:
    return session.scalar(
        select(CommitteeMember).where(
            CommitteeMember.committee_id == committee_id,
            CommitteeMember.teacher_id == teacher_id,
        )
    )
