"""Persistence helpers for committee runs, committees, and service history."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.committees.models import (
    Committee,
    CommitteeIssue,
    CommitteeMember,
    CommitteeReplacement,
    CommitteeRun,
)
from backend.modules.enrolment.models import ACTIVE_ATTEMPT_STATUSES, ThesisAttempt
from backend.modules.people.models import Teacher, TeacherAvailabilityExclusion
from backend.modules.reference.models import AcademicYear, DefenceCall, Term
from backend.modules.theses.models import ThesisSupervisor
from backend.shared.domain import (
    CommitteeStatus,
    DefenceCallKind,
    RecordStatus,
    TeacherAvailabilityStatus,
)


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


def list_attempts_for_call(
    session: Session,
    call_id: str,
    *,
    active_only: bool = True,
) -> list[ThesisAttempt]:
    query = select(ThesisAttempt).where(ThesisAttempt.call_id == call_id)
    if active_only:
        query = query.where(ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES))
    return list(session.scalars(query.order_by(ThesisAttempt.created_at, ThesisAttempt.id)).all())


def active_committee_for_attempt(
    session: Session,
    attempt_id: str,
) -> Committee | None:
    return session.scalar(
        select(Committee).where(
            Committee.attempt_id == attempt_id,
            Committee.status == CommitteeStatus.ACTIVE.value,
        )
    )


def active_committee_ids_for_attempts(
    session: Session,
    attempt_ids: list[str],
) -> set[str]:
    if not attempt_ids:
        return set()
    return set(
        session.scalars(
            select(Committee.attempt_id).where(
                Committee.attempt_id.in_(attempt_ids),
                Committee.status == CommitteeStatus.ACTIVE.value,
            )
        ).all()
    )


def active_ordinary_committee_for_thesis(
    session: Session,
    *,
    thesis_id: str,
    term_id: str,
) -> Committee | None:
    """Return the active ordinary-call committee for a thesis and term."""

    return session.scalar(
        select(Committee)
        .join(ThesisAttempt, ThesisAttempt.id == Committee.attempt_id)
        .join(DefenceCall, DefenceCall.id == Committee.call_id)
        .where(
            ThesisAttempt.thesis_id == thesis_id,
            Committee.term_id == term_id,
            Committee.status == CommitteeStatus.ACTIVE.value,
            DefenceCall.kind == DefenceCallKind.ORDINARY.value,
        )
        .order_by(Committee.created_at.desc(), Committee.id.desc())
        .limit(1)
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


def thesis_supervisor_teacher_ids(
    session: Session,
    thesis_id: str,
) -> set[str]:
    return {
        teacher_id
        for teacher_id in session.scalars(
            select(ThesisSupervisor.teacher_id).where(
                ThesisSupervisor.thesis_id == thesis_id,
                ThesisSupervisor.teacher_id.is_not(None),
            )
        ).all()
        if teacher_id is not None
    }


def get_issue(session: Session, issue_id: str) -> CommitteeIssue | None:
    return session.get(CommitteeIssue, issue_id)


def get_replacement(
    session: Session,
    replacement_id: str,
) -> CommitteeReplacement | None:
    return session.get(CommitteeReplacement, replacement_id)
