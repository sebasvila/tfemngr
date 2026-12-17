"""Persistence helpers for topic requests and theses."""

from __future__ import annotations

from typing import Any

from sqlalchemy import and_, case, exists, false, func, or_, select
from sqlalchemy.orm import Session

from backend.modules.enrolment.models import ACTIVE_ATTEMPT_STATUSES, ThesisAttempt
from backend.modules.people.models import Person, Student, Teacher
from backend.modules.reference.models import AcademicYear, DefenceCall, Degree, KnowledgeArea, Term
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.theses.models import (
    Thesis,
    ThesisAgreement,
    ThesisDegree,
    ThesisSupervisor,
    TopicRequest,
)
from backend.modules.topics.models import ConfidentialityRequest, ThesisTopic
from backend.shared.domain import (
    DefenceAppointmentState,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTopicStatus,
    ThesisVisibleState,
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


def _overview_selected_attempt_id() -> Any:
    active = (
        select(ThesisAttempt.id)
        .where(
            ThesisAttempt.thesis_id == Thesis.id,
            ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
        )
        .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
        .limit(1)
        .correlate(Thesis)
        .scalar_subquery()
    )
    latest = (
        select(ThesisAttempt.id)
        .where(ThesisAttempt.thesis_id == Thesis.id)
        .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
        .limit(1)
        .correlate(Thesis)
        .scalar_subquery()
    )
    return func.coalesce(active, latest)


def _overview_attempt_status() -> Any:
    attempt_id = _overview_selected_attempt_id()
    return (
        select(ThesisAttempt.status)
        .where(ThesisAttempt.id == attempt_id)
        .limit(1)
        .correlate(Thesis)
        .scalar_subquery()
    )


def _overview_resolved_call_id() -> Any:
    attempt_id = _overview_selected_attempt_id()
    appointment_call = (
        select(DefenceAppointment.call_id)
        .where(
            DefenceAppointment.attempt_id == attempt_id,
            DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
        )
        .order_by(DefenceAppointment.created_at.desc(), DefenceAppointment.id.desc())
        .limit(1)
        .correlate(Thesis)
        .scalar_subquery()
    )
    attempt_call = (
        select(ThesisAttempt.call_id)
        .where(ThesisAttempt.id == attempt_id)
        .limit(1)
        .correlate(Thesis)
        .scalar_subquery()
    )
    return func.coalesce(appointment_call, attempt_call)


def _overview_visible_state_expression() -> Any:
    attempt_status = _overview_attempt_status()
    agreement_accepted = (
        select(ThesisAgreement.student_accepted_at)
        .where(ThesisAgreement.thesis_id == Thesis.id)
        .limit(1)
        .correlate(Thesis)
        .scalar_subquery()
    )
    return case(
        (
            Thesis.status.in_(
                [
                    ThesisStatus.CANCELLED.value,
                    ThesisStatus.REGISTRAR_INSCRIPTION_REJECTED.value,
                ]
            ),
            ThesisVisibleState.CLOSED.value,
        ),
        (
            and_(
                attempt_status.is_not(None),
                attempt_status == ThesisAttemptStatus.DEFENDED.value,
            ),
            ThesisVisibleState.DEFENDED.value,
        ),
        (
            and_(
                attempt_status.is_not(None),
                attempt_status == ThesisAttemptStatus.UNDER_REVIEW.value,
            ),
            ThesisVisibleState.UNDER_REVIEW.value,
        ),
        (
            and_(
                attempt_status.is_not(None),
                attempt_status == ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value,
            ),
            ThesisVisibleState.APPROVED_FOR_DEFENCE.value,
        ),
        (
            and_(
                attempt_status.is_not(None),
                attempt_status == ThesisAttemptStatus.ENROLLED.value,
            ),
            ThesisVisibleState.SUBMISSION_PENDING.value,
        ),
        (attempt_status.is_not(None), ThesisVisibleState.CLOSED.value),
        (
            Thesis.status == ThesisStatus.INSCRIBED.value,
            ThesisVisibleState.ENROLMENT_PENDING.value,
        ),
        (
            Thesis.status.in_(
                [
                    ThesisStatus.AGREED.value,
                    ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value,
                ]
            ),
            ThesisVisibleState.AWAITING_INSCRIPTION.value,
        ),
        (
            Thesis.status == ThesisStatus.DRAFT.value,
            case(
                (
                    agreement_accepted.is_not(None),
                    ThesisVisibleState.AWAITING_INSCRIPTION.value,
                ),
                else_=ThesisVisibleState.STUDENT_AGREEMENT_PENDING.value,
            ),
        ),
        else_=ThesisVisibleState.CLOSED.value,
    )


def _overview_scope_conditions(
    *,
    statuses: list[ThesisStatus],
    teacher_id: str | None,
    degree_ids: frozenset[str] | None,
) -> list[Any]:
    conditions: list[Any] = [Thesis.status.in_([status.value for status in statuses])]
    if teacher_id is not None:
        supervised = select(ThesisSupervisor.thesis_id).where(
            ThesisSupervisor.teacher_id == teacher_id
        )
        owned_topics = select(ThesisTopic.id).where(ThesisTopic.owner_teacher_id == teacher_id)
        conditions.append(or_(Thesis.id.in_(supervised), Thesis.source_topic_id.in_(owned_topics)))
    if degree_ids is not None:
        if degree_ids:
            conditions.append(Thesis.degree_id.in_(degree_ids))
        else:
            conditions.append(false())
    return conditions


def _overview_search_condition(pattern: str) -> Any:
    owner_name = (
        select(Person.first_name + " " + Person.last_name)
        .join(Teacher, Teacher.person_id == Person.id)
        .join(ThesisTopic, ThesisTopic.owner_teacher_id == Teacher.id)
        .where(ThesisTopic.id == Thesis.source_topic_id)
        .limit(1)
        .correlate(Thesis)
        .scalar_subquery()
    )
    student_name = (
        select(Person.first_name + " " + Person.last_name)
        .join(Student, Student.person_id == Person.id)
        .where(Student.id == Thesis.student_id)
        .limit(1)
        .correlate(Thesis)
        .scalar_subquery()
    )
    return or_(
        Thesis.title.ilike(pattern),
        owner_name.ilike(pattern),
        student_name.ilike(pattern),
    )


def _overview_primary_degree_code() -> Any:
    return (
        select(ThesisDegree.code)
        .where(
            ThesisDegree.thesis_id == Thesis.id,
            ThesisDegree.kind == ThesisDegreeKind.PRIMARY.value,
        )
        .order_by(ThesisDegree.code)
        .limit(1)
        .correlate(Thesis)
        .scalar_subquery()
    )


def list_overview_theses(
    session: Session,
    *,
    statuses: list[ThesisStatus],
    teacher_id: str | None = None,
    degree_ids: frozenset[str] | None = None,
    search: str | None = None,
    degree_code: str | None = None,
    confidentiality: str | None = None,
    call_kind: str | None = None,
    academic_year_code: str | None = None,
    term_code: str | None = None,
    no_call: bool = False,
    visible_state: str | None = None,
    limit: int,
    offset: int,
) -> tuple[list[Thesis], int]:
    """List current theses for the oversight and in-progress views.

    ``degree_ids`` contains exact coordinator scopes and matches the thesis's
    primary degree. ``None`` means all records.
    """

    conditions = _overview_scope_conditions(
        statuses=statuses,
        teacher_id=teacher_id,
        degree_ids=degree_ids,
    )
    if search and search.strip():
        conditions.append(_overview_search_condition(f"%{search.strip()}%"))
    if degree_code:
        conditions.append(
            Thesis.id.in_(
                select(ThesisDegree.thesis_id).where(
                    ThesisDegree.kind == ThesisDegreeKind.PRIMARY.value,
                    ThesisDegree.code == degree_code,
                )
            )
        )
    if confidentiality == "NOT_CONFIDENTIAL":
        conditions.append(
            ~exists(
                select(ConfidentialityRequest.id)
                .where(ConfidentialityRequest.topic_id == Thesis.source_topic_id)
                .correlate(Thesis)
            )
        )
    elif confidentiality:
        conditions.append(
            exists(
                select(ConfidentialityRequest.id)
                .where(
                    ConfidentialityRequest.topic_id == Thesis.source_topic_id,
                    ConfidentialityRequest.status == confidentiality,
                )
                .correlate(Thesis)
            )
        )
    resolved_call_id = _overview_resolved_call_id()
    if no_call:
        conditions.append(
            ~exists(
                select(DefenceCall.id).where(DefenceCall.id == resolved_call_id).correlate(Thesis)
            )
        )
    elif call_kind or academic_year_code or term_code:
        call_query = (
            select(DefenceCall.id).where(DefenceCall.id == resolved_call_id).correlate(Thesis)
        )
        if call_kind:
            call_query = call_query.where(DefenceCall.kind == call_kind)
        if term_code or academic_year_code:
            call_query = call_query.join(Term, Term.id == DefenceCall.term_id)
            if term_code:
                call_query = call_query.where(Term.code == term_code)
            if academic_year_code:
                call_query = call_query.join(
                    AcademicYear,
                    AcademicYear.id == Term.academic_year_id,
                ).where(AcademicYear.code == academic_year_code)
        conditions.append(exists(call_query))
    if visible_state is not None:
        conditions.append(_overview_visible_state_expression() == visible_state)
    total = session.scalar(select(func.count()).select_from(Thesis).where(*conditions)) or 0
    statement = (
        select(Thesis)
        .where(*conditions)
        .order_by(Thesis.updated_at.desc(), Thesis.id)
        .limit(limit)
        .offset(offset)
    )
    rows = list(session.scalars(statement).all())
    return rows, total


def overview_thesis_options(
    session: Session,
    *,
    statuses: list[ThesisStatus],
    teacher_id: str | None = None,
    degree_ids: frozenset[str] | None = None,
) -> tuple[list[str], list[tuple[str, str, str, str]], bool]:
    """Load overview degree/call filter options for the scoped theses."""

    conditions = _overview_scope_conditions(
        statuses=statuses,
        teacher_id=teacher_id,
        degree_ids=degree_ids,
    )
    thesis_ids = list(
        session.scalars(
            select(Thesis.id).where(*conditions).order_by(Thesis.updated_at.desc(), Thesis.id)
        ).all()
    )
    if not thesis_ids:
        return [], [], False

    degree_rows = session.execute(
        select(Thesis.id, ThesisDegree.code)
        .join(ThesisDegree, ThesisDegree.thesis_id == Thesis.id)
        .where(
            Thesis.id.in_(thesis_ids),
            ThesisDegree.kind == ThesisDegreeKind.PRIMARY.value,
        )
        .order_by(Thesis.id, ThesisDegree.code)
    ).all()
    degree_codes: dict[str, str] = {}
    for thesis_id, code in degree_rows:
        degree_codes.setdefault(thesis_id, str(code))

    attempt_rows = list(
        session.scalars(
            select(ThesisAttempt)
            .where(ThesisAttempt.thesis_id.in_(thesis_ids))
            .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
        ).all()
    )
    attempts_by_thesis: dict[str, list[ThesisAttempt]] = {}
    for attempt_row in attempt_rows:
        attempts_by_thesis.setdefault(attempt_row.thesis_id, []).append(attempt_row)
    selected_attempts = {
        thesis_id: next(
            (row for row in rows if row.status in ACTIVE_ATTEMPT_STATUSES),
            rows[0],
        )
        for thesis_id, rows in attempts_by_thesis.items()
    }
    attempt_ids = {attempt.id for attempt in selected_attempts.values()}
    confirmed_by_attempt: dict[str, DefenceAppointment] = {}
    if attempt_ids:
        for appointment_row in session.scalars(
            select(DefenceAppointment)
            .where(
                DefenceAppointment.attempt_id.in_(attempt_ids),
                DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
            )
            .order_by(DefenceAppointment.created_at.desc(), DefenceAppointment.id.desc())
        ).all():
            confirmed_by_attempt.setdefault(appointment_row.attempt_id, appointment_row)

    call_ids = {
        confirmed_by_attempt[attempt.id].call_id
        if attempt.id in confirmed_by_attempt
        else attempt.call_id
        for attempt in selected_attempts.values()
    }
    call_rows = (
        session.execute(
            select(
                DefenceCall.id,
                DefenceCall.kind,
                AcademicYear.code,
                Term.code,
                Term.name,
            )
            .select_from(DefenceCall)
            .outerjoin(Term, Term.id == DefenceCall.term_id)
            .outerjoin(AcademicYear, AcademicYear.id == Term.academic_year_id)
            .where(DefenceCall.id.in_(call_ids))
        ).all()
        if call_ids
        else []
    )
    calls_by_id = {
        call_id: (kind, year_code, term_code, term_name)
        for call_id, kind, year_code, term_code, term_name in call_rows
    }
    calls: dict[tuple[str, str, str], tuple[str, str, str, str]] = {}
    has_no_call = False
    for thesis_id in thesis_ids:
        attempt = selected_attempts.get(thesis_id)
        if attempt is None:
            has_no_call = True
            continue
        appointment = confirmed_by_attempt.get(attempt.id)
        call_id = appointment.call_id if appointment is not None else attempt.call_id
        call_info = calls_by_id.get(call_id)
        if call_info is None:
            has_no_call = True
            continue
        kind, year_code, term_code, term_name = call_info
        key = (str(kind), str(year_code or ""), str(term_code or ""))
        calls.setdefault(
            key,
            (str(kind), str(year_code or ""), str(term_code or ""), str(term_name or "")),
        )
    return sorted(set(degree_codes.values())), list(calls.values()), has_no_call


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


def latest_theses_for_topic_students(
    session: Session,
    pairs: list[tuple[str, str]],
) -> dict[tuple[str, str], Thesis]:
    """Load the latest thesis, including cancelled tombstones, per topic and student."""

    unique_pairs = list(dict.fromkeys(pairs))
    if not unique_pairs:
        return {}
    rows = session.scalars(
        select(Thesis)
        .where(
            or_(
                *(
                    and_(
                        Thesis.source_topic_id == topic_id,
                        Thesis.student_id == student_id,
                    )
                    for topic_id, student_id in unique_pairs
                )
            )
        )
        .order_by(
            Thesis.source_topic_id,
            Thesis.student_id,
            Thesis.created_at.desc(),
            Thesis.id.desc(),
        )
    ).all()
    latest: dict[tuple[str, str], Thesis] = {}
    for thesis in rows:
        latest.setdefault((thesis.source_topic_id, thesis.student_id), thesis)
    return latest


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
