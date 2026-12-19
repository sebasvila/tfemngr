"""Shared eligibility and enrolment consignation commands.

Both the singular Registrar actions panel and the CSV apply handlers call these
functions. Transport-specific row/task bookkeeping stays outside.
"""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.enrolment.models import (
    ACTIVE_ATTEMPT_STATUSES,
    EligibilityDecision,
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.notifications.templates import (
    ELIGIBILITY_CONFIRMED_TEMPLATE,
    ELIGIBILITY_CORRECTION_TEMPLATE,
    LATE_ENROLMENT_ACCEPTED_TEMPLATE,
)
from backend.modules.notifications.workflow import notify_student
from backend.modules.people.models import Student
from backend.modules.reference.models import AcademicYear, DefenceCall, Term
from backend.modules.registrar.models import RegistrarEvent
from backend.modules.theses.models import Thesis
from backend.shared.domain import (
    DefenceCallKind,
    EligibilityResult,
    EligibilitySource,
    RegistrarEventStatus,
    RegistrarEventType,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.time import utc_now


class EligibilityCommandError(Exception):
    """A domain validation failure while consigning eligibility."""

    def __init__(self, code: str, field: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message


class EnrolmentCommandError(Exception):
    """A domain validation failure while consigning enrolment."""

    def __init__(self, code: str, field: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message


def _format_school(value: datetime, timezone: str) -> str:
    return value.astimezone(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M")


def _reason_text(reason_code: str | None, reason_text: str | None) -> str:
    text = (reason_text or "").strip()
    if text:
        return text
    code = (reason_code or "").strip().upper()
    return code.replace("_", " ").lower() or "—"


def _notify_eligibility(
    session: Session,
    actor: Actor,
    context: RequestContext,
    *,
    decision: EligibilityDecision,
    thesis: Thesis,
    previous: EligibilityDecision | None,
) -> None:
    previously_notified = (
        previous is not None
        and previous.result == EligibilityResult.ELIGIBLE.value
        and previous.notified_at is not None
    )
    if decision.result == EligibilityResult.ELIGIBLE.value:
        template = (
            ELIGIBILITY_CORRECTION_TEMPLATE
            if previously_notified
            else ELIGIBILITY_CONFIRMED_TEMPLATE
        )
    elif previously_notified:
        template = ELIGIBILITY_CORRECTION_TEMPLATE
    else:
        return

    variables = {
        "title": thesis.title,
        "reason": _reason_text(decision.reason_code, decision.reason_text),
    }
    event = notify_student(
        session,
        student_id=decision.student_id,
        template=template,
        variables=variables,
        dedupe_key=f"eligibility:{decision.id}",
        aggregate_type="eligibility_decision",
        aggregate_id=decision.id,
        request_id=context.request_id,
        exclude_person_id=actor.user.person_id,
    )
    if event is not None:
        decision.notified_at = utc_now()


def record_eligibility_decision(
    session: Session,
    actor: Actor,
    context: RequestContext,
    *,
    thesis: Thesis,
    student: Student,
    year: AcademicYear | None,
    result: EligibilityResult,
    reason_code: str | None,
    reason_text: str | None,
    external_reference: str,
    decided_at: datetime,
    supersedes_decision_id: str | None = None,
    correction_reason: str | None = None,
    notes: str | None = None,
    task_id: str | None = None,
    item_id: str | None = None,
) -> tuple[RegistrarEvent, EligibilityDecision]:
    """Record an initial or corrected official eligibility decision."""

    external_reference = external_reference.strip()
    if not external_reference:
        raise EligibilityCommandError(
            "ROW_REQUIRED",
            "external_reference",
            "The external reference is required.",
        )
    reason_code = (reason_code or "").strip().upper() or None
    reason_text = (reason_text or "").strip() or None
    correction_reason = (correction_reason or "").strip() or None

    existing = session.scalar(
        select(EligibilityDecision).where(
            EligibilityDecision.external_reference == external_reference
        )
    )
    if existing is not None:
        if existing.thesis_id != thesis.id or existing.result != result.value:
            raise EligibilityCommandError(
                "ROW_REFERENCE_CONFLICT",
                "external_reference",
                "The external reference belongs to another eligibility decision.",
            )
        event = (
            session.get(RegistrarEvent, existing.event_id)
            if existing.event_id is not None
            else None
        )
        if event is None:
            raise EligibilityCommandError(
                "ROW_REFERENCE_CONFLICT",
                "external_reference",
                "The existing decision has no registrar event.",
            )
        return event, existing

    attempt = session.scalar(
        select(ThesisAttempt.id).where(ThesisAttempt.thesis_id == thesis.id).limit(1)
    )
    if attempt is not None:
        raise EligibilityCommandError(
            "ELIGIBILITY_CORRECTION_WINDOW_CLOSED",
            "eligibility",
            "Eligibility cannot be recorded or corrected after an enrolment attempt exists.",
        )

    if result is EligibilityResult.NOT_ELIGIBLE:
        if reason_code is None:
            raise EligibilityCommandError(
                "ROW_REASON_REQUIRED",
                "reason_code",
                "A negative eligibility result requires a reason code.",
            )
        if reason_code == "OTHER" and reason_text is None:
            raise EligibilityCommandError(
                "ROW_REASON_REQUIRED",
                "reason_text",
                "A reason text is required when the reason code is OTHER.",
            )
    elif reason_code is not None or reason_text is not None:
        raise EligibilityCommandError(
            "ROW_INVALID",
            "reason_code",
            "A positive result cannot carry a rejection reason.",
        )

    previous: EligibilityDecision | None = None
    if supersedes_decision_id:
        previous = session.get(EligibilityDecision, supersedes_decision_id)
        if previous is None or previous.thesis_id != thesis.id:
            raise EligibilityCommandError(
                "ROW_UNKNOWN_REFERENCE",
                "supersedes_decision_id",
                "The superseded decision does not exist for this thesis.",
            )
        if previous.superseded_by_id is not None:
            raise EligibilityCommandError(
                "ROW_REFERENCE_CONFLICT",
                "supersedes_decision_id",
                "The superseded decision has already been replaced.",
            )
        if correction_reason is None:
            raise EligibilityCommandError(
                "ROW_CORRECTION_REASON_REQUIRED",
                "correction_reason",
                "A correction reason is required.",
            )
    else:
        current = session.scalar(
            select(EligibilityDecision.id)
            .where(
                EligibilityDecision.thesis_id == thesis.id,
                EligibilityDecision.superseded_by_id.is_(None),
            )
            .limit(1)
        )
        if current is not None:
            raise EligibilityCommandError(
                "CURRENT_DECISION_EXISTS",
                "supersedes_decision_id",
                "A current decision exists; use correction mode to supersede it.",
            )

    event = RegistrarEvent(
        task_id=task_id,
        item_id=item_id,
        thesis_id=thesis.id,
        student_id=student.id,
        event_type=(
            RegistrarEventType.ELIGIBILITY_CORRECTED.value
            if previous is not None
            else RegistrarEventType.ELIGIBILITY_RECORDED.value
        ),
        status=RegistrarEventStatus.APPLIED.value,
        external_reference=external_reference,
        academic_year_id=year.id if year is not None else None,
        notes=(notes or "").strip() or reason_text,
        dedupe_key=f"eligibility:{external_reference}",
        created_by_user_id=actor.user_id,
        applied_at=utc_now(),
    )
    session.add(event)
    session.flush()

    decision = EligibilityDecision(
        thesis_id=thesis.id,
        student_id=student.id,
        result=result.value,
        source=EligibilitySource.REGISTRAR_RESULT.value,
        reason_code=reason_code,
        reason_text=reason_text,
        external_reference=external_reference,
        decided_at=decided_at,
        event_id=event.id,
        student_visible=True,
    )
    session.add(decision)
    session.flush()
    if previous is not None:
        previous.superseded_by_id = decision.id
        previous.correction_reason = correction_reason
    _notify_eligibility(
        session,
        actor,
        context,
        decision=decision,
        thesis=thesis,
        previous=previous,
    )
    record_audit(
        session,
        action=(
            "eligibility.decision.corrected"
            if previous is not None
            else "eligibility.decision.recorded"
        ),
        entity_type="eligibility_decision",
        entity_id=decision.id,
        actor_user_id=actor.user_id,
        request_id=context.request_id,
        ip_address=context.ip_address,
        after={
            "thesis_id": thesis.id,
            "academic_year_id": year.id if year is not None else None,
            "result": decision.result,
            "event_id": event.id,
            "supersedes_decision_id": previous.id if previous is not None else None,
        },
    )
    return event, decision


def _attempt_for(
    session: Session,
    *,
    thesis_id: str,
    term_id: str,
    call_id: str,
) -> ThesisAttempt | None:
    return session.scalar(
        select(ThesisAttempt).where(
            ThesisAttempt.thesis_id == thesis_id,
            ThesisAttempt.term_id == term_id,
            ThesisAttempt.call_id == call_id,
        )
    )


def _ordinary_attempt(
    session: Session,
    *,
    thesis_id: str,
    term_id: str,
) -> ThesisAttempt | None:
    ordinary_call = session.scalar(
        select(DefenceCall).where(
            DefenceCall.term_id == term_id,
            DefenceCall.kind == DefenceCallKind.ORDINARY.value,
        )
    )
    if ordinary_call is None:
        return None
    return _attempt_for(
        session,
        thesis_id=thesis_id,
        term_id=term_id,
        call_id=ordinary_call.id,
    )


def _term_enrolment_for(
    session: Session,
    *,
    student_id: str,
    thesis_id: str,
    term_id: str,
) -> TermEnrolment | None:
    rows = list(
        session.scalars(
            select(TermEnrolment)
            .where(
                TermEnrolment.student_id == student_id,
                TermEnrolment.thesis_id == thesis_id,
                TermEnrolment.term_id == term_id,
            )
            .order_by(TermEnrolment.created_at.desc(), TermEnrolment.id.desc())
        ).all()
    )
    for row in rows:
        if row.status == TermEnrolmentStatus.ACTIVE.value:
            return row
    return rows[0] if rows else None


def _other_active_term_enrolment(
    session: Session,
    *,
    student_id: str,
    exclude_id: str | None = None,
) -> TermEnrolment | None:
    query = select(TermEnrolment).where(
        TermEnrolment.student_id == student_id,
        TermEnrolment.status == TermEnrolmentStatus.ACTIVE.value,
    )
    if exclude_id is not None:
        query = query.where(TermEnrolment.id != exclude_id)
    return session.scalar(query.limit(1))


def _ensure_outcome(
    session: Session,
    *,
    thesis_id: str,
    term_id: str,
    attempt: ThesisAttempt,
) -> ThesisTermOutcome:
    outcome = session.scalar(
        select(ThesisTermOutcome).where(
            ThesisTermOutcome.thesis_id == thesis_id,
            ThesisTermOutcome.term_id == term_id,
        )
    )
    if outcome is None:
        outcome = ThesisTermOutcome(
            thesis_id=thesis_id,
            term_id=term_id,
            term_enrolment_id=attempt.term_enrolment_id,
            status=ThesisTermOutcomeStatus.PENDING.value,
            source_attempt_id=attempt.id,
        )
        session.add(outcome)
        session.flush()
    else:
        if outcome.source_attempt_id is None:
            outcome.source_attempt_id = attempt.id
        if outcome.term_enrolment_id is None:
            outcome.term_enrolment_id = attempt.term_enrolment_id
    return outcome


def _current_decision_for_thesis(
    session: Session,
    thesis_id: str,
) -> EligibilityDecision | None:
    return session.scalar(
        select(EligibilityDecision)
        .where(
            EligibilityDecision.thesis_id == thesis_id,
            EligibilityDecision.superseded_by_id.is_(None),
        )
        .limit(1)
    )


def _is_eligible_for_call(
    decision: EligibilityDecision | None,
    call: DefenceCall,
) -> bool:
    return (
        decision is not None
        and decision.result == EligibilityResult.ELIGIBLE.value
        and decision.decided_at <= call.enrolment_closes_at
    )


def _grant_standing_eligibility(
    session: Session,
    actor: Actor,
    context: RequestContext,
    *,
    thesis: Thesis,
    student: Student,
    event: RegistrarEvent,
    correction_reason: str,
) -> EligibilityDecision:
    """Record the positive standing eligibility implied by a manual enrolment."""

    current = _current_decision_for_thesis(session, thesis.id)
    if current is not None and current.result == EligibilityResult.ELIGIBLE.value:
        return current
    decision = EligibilityDecision(
        thesis_id=thesis.id,
        student_id=student.id,
        result=EligibilityResult.ELIGIBLE.value,
        source=EligibilitySource.REGISTRAR_ENROLMENT_RECONCILIATION.value,
        reason_code="ENROLMENT_CONFIRMED",
        reason_text=correction_reason,
        external_reference=f"recon:{event.id}",
        decided_at=utc_now(),
        reconciliation_event_id=event.id,
        student_visible=True,
    )
    session.add(decision)
    session.flush()
    if current is not None:
        current.superseded_by_id = decision.id
        current.correction_reason = correction_reason
    record_audit(
        session,
        action="eligibility.decision.reconciled",
        entity_type="eligibility_decision",
        entity_id=decision.id,
        actor_user_id=actor.user_id,
        request_id=context.request_id,
        ip_address=context.ip_address,
        after={
            "thesis_id": thesis.id,
            "student_id": student.id,
            "result": decision.result,
            "reconciliation_event_id": event.id,
            "supersedes_decision_id": current.id if current is not None else None,
            "correction_reason": correction_reason,
        },
    )
    return decision


def _notify_late(
    session: Session,
    actor: Actor,
    context: RequestContext,
    *,
    event: RegistrarEvent,
    thesis: Thesis,
    term: Term,
    call: DefenceCall,
    reason: str,
) -> None:
    notify_student(
        session,
        student_id=event.student_id or "",
        template=LATE_ENROLMENT_ACCEPTED_TEMPLATE,
        variables={
            "title": thesis.title,
            "term": f"{term.code} — {term.name}",
            "call": f"{call.code} — {call.name}",
            "reason": reason,
        },
        dedupe_key=f"late-enrolment:{event.id}",
        aggregate_type="registrar_event",
        aggregate_id=event.id,
        request_id=context.request_id,
        exclude_person_id=actor.user.person_id,
    )


def _validate_enrolment_window(
    *,
    source: ThesisAttemptEnrolmentSource,
    call: DefenceCall,
    enrolled_on: date,
    late_reason: str | None,
) -> None:
    if source is ThesisAttemptEnrolmentSource.LATE_ORDINARY:
        if not late_reason:
            raise EnrolmentCommandError(
                "ROW_REASON_REQUIRED",
                "late_reason",
                "A late ordinary enrolment requires a reason.",
            )
        if enrolled_on > call.submission_deadline.date():
            raise EnrolmentCommandError(
                "ROW_WINDOW_CLOSED",
                "enrolled_on",
                "Late ordinary enrolment is closed after the submission deadline.",
            )
        return
    if late_reason:
        raise EnrolmentCommandError(
            "ROW_INVALID",
            "late_reason",
            "A late reason is only valid for a late ordinary enrolment.",
        )
    if source is ThesisAttemptEnrolmentSource.ORDINARY and not (
        call.enrolment_opens_at.date() <= enrolled_on <= call.enrolment_closes_at.date()
    ):
        raise EnrolmentCommandError(
            "ROW_WINDOW_CLOSED",
            "enrolled_on",
            "The confirmation is outside the call's enrolment window.",
        )


def confirm_enrolment_attempt(
    session: Session,
    actor: Actor,
    context: RequestContext,
    *,
    thesis: Thesis,
    student: Student,
    year: AcademicYear,
    term: Term,
    call: DefenceCall,
    source: ThesisAttemptEnrolmentSource,
    external_reference: str,
    enrolled_at: datetime,
    late_reason: str | None = None,
    correction_reason: str | None = None,
    grant_eligibility: bool = False,
    expected_attempt_id: str | None = None,
    notes: str | None = None,
    task_id: str | None = None,
    item_id: str | None = None,
) -> tuple[RegistrarEvent, ThesisAttempt, bool]:
    """Record an initial or corrected enrolment confirmation."""

    external_reference = external_reference.strip()
    if not external_reference:
        raise EnrolmentCommandError(
            "ROW_REQUIRED",
            "external_reference",
            "The external reference is required.",
        )
    late_reason = (late_reason or "").strip() or None
    correction_reason = (correction_reason or "").strip() or None

    existing_event = session.scalar(
        select(RegistrarEvent).where(RegistrarEvent.dedupe_key == f"enrolment:{external_reference}")
    )
    if existing_event is not None:
        existing_attempt = session.scalar(
            select(ThesisAttempt).where(ThesisAttempt.registrar_event_id == existing_event.id)
        )
        if (
            existing_attempt is None
            or existing_event.thesis_id != thesis.id
            or existing_attempt.term_id != term.id
            or existing_attempt.call_id != call.id
        ):
            raise EnrolmentCommandError(
                "ROW_REFERENCE_CONFLICT",
                "external_reference",
                "The external reference belongs to another enrolment.",
            )
        return existing_event, existing_attempt, False

    _validate_enrolment_window(
        source=source,
        call=call,
        enrolled_on=enrolled_at.date(),
        late_reason=late_reason,
    )

    is_additional = source is ThesisAttemptEnrolmentSource.ADDITIONAL
    if call.kind == DefenceCallKind.ORDINARY.value and is_additional:
        raise EnrolmentCommandError(
            "ROW_MISMATCH",
            "call_id",
            "An additional enrolment requires the additional call.",
        )
    if call.kind != DefenceCallKind.ORDINARY.value and not is_additional:
        raise EnrolmentCommandError(
            "ROW_MISMATCH",
            "call_id",
            "The additional call accepts only additional enrolments.",
        )
    if grant_eligibility and is_additional:
        raise EnrolmentCommandError(
            "ROW_INVALID",
            "grant_eligibility",
            "An additional enrolment does not grant eligibility.",
        )

    needs_grant = False
    if not is_additional:
        current_decision = _current_decision_for_thesis(session, thesis.id)
        if not _is_eligible_for_call(current_decision, call):
            needs_grant = True
            if not grant_eligibility:
                if current_decision is None:
                    message = (
                        "A positive standing eligibility decision is required "
                        "before the ordinary call closes."
                    )
                elif current_decision.result != EligibilityResult.ELIGIBLE.value:
                    message = "The current standing eligibility decision is negative."
                else:
                    message = (
                        "The standing eligibility decision is not effective before the call closes."
                    )
                raise EnrolmentCommandError(
                    "ELIGIBILITY_REQUIRED",
                    "eligibility",
                    message,
                )
            if Permission.ENROLMENT_CORRECTION not in actor.permissions:
                raise EnrolmentCommandError(
                    "ELIGIBILITY_GRANT_FORBIDDEN",
                    "grant_eligibility",
                    "This account cannot grant eligibility through a manual enrolment.",
                )
            if correction_reason is None:
                raise EnrolmentCommandError(
                    "ROW_CORRECTION_REASON_REQUIRED",
                    "correction_reason",
                    "A correction reason is required to grant eligibility.",
                )

    if is_additional:
        ordinary = _ordinary_attempt(
            session,
            thesis_id=thesis.id,
            term_id=term.id,
        )
        if ordinary is None:
            raise EnrolmentCommandError(
                "ROW_MISMATCH",
                "enrolment_source",
                "An ordinary attempt is required before additional enrolment.",
            )
        if ordinary.status in ACTIVE_ATTEMPT_STATUSES:
            raise EnrolmentCommandError(
                "ROW_MISMATCH",
                "enrolment_source",
                "The ordinary attempt must be terminal before additional enrolment.",
            )

    attempt = _attempt_for(
        session,
        thesis_id=thesis.id,
        term_id=term.id,
        call_id=call.id,
    )
    reactivating = False
    if attempt is not None:
        if expected_attempt_id and attempt.id != expected_attempt_id:
            raise EnrolmentCommandError(
                "STALE_ATTEMPT",
                "expected_attempt_id",
                "The attempt changed; reload the current fact.",
            )
        if attempt.status == ThesisAttemptStatus.CANCELLED.value:
            if correction_reason is None:
                raise EnrolmentCommandError(
                    "ROW_CORRECTION_REASON_REQUIRED",
                    "correction_reason",
                    "A correction reason is required to reactivate a cancelled attempt.",
                )
            if Permission.ENROLMENT_CANCEL not in actor.permissions:
                raise EnrolmentCommandError(
                    "ROW_RECONCILIATION_REQUIRED",
                    "external_reference",
                    "Re-enrolment after cancellation requires a privileged correction.",
                )
            reactivating = True
        elif attempt.status in ACTIVE_ATTEMPT_STATUSES:
            raise EnrolmentCommandError(
                "ACTIVE_ATTEMPT_EXISTS",
                "external_reference",
                "An active attempt already exists for this call.",
            )
        else:
            raise EnrolmentCommandError(
                "ATTEMPT_CLOSED",
                "external_reference",
                "The attempt is closed; start a new procedure.",
            )

    other_active = session.scalar(
        select(ThesisAttempt.id)
        .where(
            ThesisAttempt.thesis_id == thesis.id,
            ThesisAttempt.term_id == term.id,
            ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
        )
        .limit(1)
    )
    if other_active is not None:
        raise EnrolmentCommandError(
            "ACTIVE_ATTEMPT_EXISTS",
            "external_reference",
            "Another active attempt exists for this term.",
        )

    if is_additional:
        enrolment = _term_enrolment_for(
            session,
            student_id=student.id,
            thesis_id=thesis.id,
            term_id=term.id,
        )
        if enrolment is None or enrolment.status != TermEnrolmentStatus.ACTIVE.value:
            raise EnrolmentCommandError(
                "ACTIVE_TERM_ENROLMENT_REQUIRED",
                "term_enrolment",
                "An active term enrolment is required for additional-call enrolment.",
            )
    else:
        owning: TermEnrolment | None = None
        if attempt is not None:
            owning = session.get(TermEnrolment, attempt.term_enrolment_id)
        if reactivating and owning is not None:
            enrolment = owning
        else:
            enrolment = _term_enrolment_for(
                session,
                student_id=student.id,
                thesis_id=thesis.id,
                term_id=term.id,
            )
        if reactivating and enrolment is not None:
            if enrolment.status == TermEnrolmentStatus.CANCELLED.value:
                other_enrolment = _other_active_term_enrolment(
                    session,
                    student_id=student.id,
                    exclude_id=enrolment.id,
                )
                if other_enrolment is not None:
                    raise EnrolmentCommandError(
                        "ACTIVE_TERM_ENROLMENT_EXISTS",
                        "term_enrolment",
                        "The student already has an active term enrolment for another "
                        "thesis or term.",
                    )
                before_enrolment = {
                    "status": enrolment.status,
                    "terminal_at": enrolment.terminal_at,
                    "terminal_reason": enrolment.terminal_reason,
                }
                enrolment.status = TermEnrolmentStatus.ACTIVE.value
                enrolment.terminal_at = None
                enrolment.terminal_reason = None
                record_audit(
                    session,
                    action="term_enrolment.reactivated",
                    entity_type="term_enrolment",
                    entity_id=enrolment.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before_enrolment,
                    after={
                        "status": enrolment.status,
                        "terminal_at": None,
                        "terminal_reason": None,
                        "attempt_id": attempt.id if attempt is not None else None,
                    },
                )
            elif enrolment.status != TermEnrolmentStatus.ACTIVE.value:
                raise EnrolmentCommandError(
                    "ATTEMPT_CLOSED",
                    "term_enrolment",
                    "The term enrolment is closed; start a new procedure.",
                )
        elif enrolment is None:
            other_enrolment = _other_active_term_enrolment(
                session,
                student_id=student.id,
            )
            if other_enrolment is not None:
                raise EnrolmentCommandError(
                    "ACTIVE_TERM_ENROLMENT_EXISTS",
                    "term_enrolment",
                    "The student already has an active term enrolment for another thesis or term.",
                )
            enrolment = TermEnrolment(
                student_id=student.id,
                thesis_id=thesis.id,
                term_id=term.id,
                status=TermEnrolmentStatus.ACTIVE.value,
            )
            session.add(enrolment)
            session.flush()
            record_audit(
                session,
                action="term_enrolment.created",
                entity_type="term_enrolment",
                entity_id=enrolment.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "student_id": enrolment.student_id,
                    "thesis_id": enrolment.thesis_id,
                    "term_id": enrolment.term_id,
                    "status": enrolment.status,
                },
            )
        elif enrolment.status != TermEnrolmentStatus.ACTIVE.value:
            raise EnrolmentCommandError(
                "ATTEMPT_CLOSED",
                "term_enrolment",
                "The term enrolment is closed; start a new procedure.",
            )

    event = RegistrarEvent(
        task_id=task_id,
        item_id=item_id,
        thesis_id=thesis.id,
        student_id=student.id,
        event_type=(
            RegistrarEventType.ENROLMENT_REACTIVATED.value
            if reactivating
            else RegistrarEventType.ENROLMENT_CONFIRMED.value
        ),
        status=RegistrarEventStatus.APPLIED.value,
        external_reference=external_reference,
        academic_year_id=year.id,
        notes=(notes or "").strip() or late_reason or correction_reason,
        dedupe_key=f"enrolment:{external_reference}",
        created_by_user_id=actor.user_id,
        applied_at=utc_now(),
    )
    session.add(event)
    session.flush()
    if needs_grant:
        _grant_standing_eligibility(
            session,
            actor,
            context,
            thesis=thesis,
            student=student,
            event=event,
            correction_reason=correction_reason or "",
        )

    if attempt is None:
        attempt = ThesisAttempt(
            term_enrolment_id=enrolment.id,
            thesis_id=thesis.id,
            student_id=student.id,
            term_id=term.id,
            call_id=call.id,
            status=ThesisAttemptStatus.ENROLLED.value,
            enrolment_source=source.value,
            enrolment_confirmed_at=enrolled_at,
            registrar_event_id=event.id,
            late_reason=late_reason
            if source is ThesisAttemptEnrolmentSource.LATE_ORDINARY
            else None,
            late_confirmation_reference=(
                external_reference if source is ThesisAttemptEnrolmentSource.LATE_ORDINARY else None
            ),
        )
        session.add(attempt)
        session.flush()
    else:
        attempt.term_enrolment_id = enrolment.id
        attempt.status = ThesisAttemptStatus.ENROLLED.value
        attempt.enrolment_source = source.value
        attempt.enrolment_confirmed_at = enrolled_at
        attempt.registrar_event_id = event.id
        attempt.cancellation_reason = None
        attempt.cancelled_at = None
        attempt.late_reason = (
            late_reason if source is ThesisAttemptEnrolmentSource.LATE_ORDINARY else None
        )
        attempt.late_confirmation_reference = (
            external_reference if source is ThesisAttemptEnrolmentSource.LATE_ORDINARY else None
        )
    _ensure_outcome(
        session,
        thesis_id=thesis.id,
        term_id=term.id,
        attempt=attempt,
    )
    record_audit(
        session,
        action=("enrolment.attempt.reactivated" if reactivating else "enrolment.attempt.created"),
        entity_type="thesis_attempt",
        entity_id=attempt.id,
        actor_user_id=actor.user_id,
        request_id=context.request_id,
        ip_address=context.ip_address,
        after={
            "thesis_id": thesis.id,
            "term_id": term.id,
            "call_id": call.id,
            "status": attempt.status,
            "enrolment_source": attempt.enrolment_source,
        },
    )
    if source is ThesisAttemptEnrolmentSource.LATE_ORDINARY:
        _notify_late(
            session,
            actor,
            context,
            event=event,
            thesis=thesis,
            term=term,
            call=call,
            reason=late_reason or "—",
        )
    return event, attempt, reactivating
