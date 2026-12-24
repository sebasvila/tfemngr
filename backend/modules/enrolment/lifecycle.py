"""Term-enrolment and thesis-attempt transition service (Phase 3 P3.1)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from backend.modules.audit.service import record_audit
from backend.modules.enrolment.models import (
    ACTIVE_ATTEMPT_STATUSES,
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.identity.context import Actor
from backend.modules.identity.roles import Permission, Role
from backend.modules.reference.models import DefenceCall
from backend.modules.scheduling import calendar as scheduling_calendar
from backend.modules.scheduling.models import DefenceAppointment
from backend.shared.domain import (
    DefenceAppointmentState,
    DefenceCallKind,
    RecordStatus,
    TermEnrolmentStatus,
    ThesisAttemptStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.time import as_utc, utc_now

SCHEDULABLE_ATTEMPT_STATUSES = (
    ThesisAttemptStatus.ENROLLED.value,
    ThesisAttemptStatus.UNDER_REVIEW.value,
    ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value,
)
_ACTIVE_APPOINTMENT_STATES = (
    DefenceAppointmentState.PROVISIONAL.value,
    DefenceAppointmentState.CONFIRMED.value,
)


class LifecycleError(Exception):
    """A domain validation failure in attempt/term-enrolment transitions."""

    def __init__(self, code: str, field: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message


NotificationHook = Callable[
    [Session, ThesisAttempt, list[str], datetime, datetime, str | None],
    None,
]
ReconciliationHook = Callable[[Session, ThesisAttempt], None]


class AttemptLifecycleNotifications:
    """No-op attempt lifecycle notification hook boundary.

    P3.4 installs the consolidated notification implementation; P3.1 keeps the
    transactional hook contract without sending or queueing any message.
    """

    def on_attempt_expired(
        self,
        session: Session,
        attempt: ThesisAttempt,
        cancelled_appointment_ids: list[str],
        effective_at: datetime,
        now: datetime,
        request_id: str | None = None,
    ) -> None:
        del session, attempt, cancelled_appointment_ids, effective_at, now, request_id
        return None


def _flush(session: Session) -> None:
    try:
        session.flush()
    except StaleDataError as exc:
        raise LifecycleError(
            "STALE_ATTEMPT",
            "attempt",
            "The attempt was modified by another transaction; reload and retry.",
        ) from exc


def _attempt(session: Session, attempt_id: str) -> ThesisAttempt:
    attempt = session.get(ThesisAttempt, attempt_id)
    if attempt is None:
        raise LifecycleError("NOT_FOUND", "attempt", "The thesis attempt does not exist.")
    return attempt


def _call(session: Session, attempt: ThesisAttempt) -> DefenceCall:
    call = session.get(DefenceCall, attempt.call_id)
    if call is None:
        raise LifecycleError("NOT_FOUND", "call", "The defence call does not exist.")
    return call


def mark_under_review(
    session: Session,
    attempt_id: str,
    *,
    at: datetime,
) -> ThesisAttempt:
    """Move an enrolled attempt to under-review on first submission."""

    attempt = _attempt(session, attempt_id)
    if attempt.status == ThesisAttemptStatus.UNDER_REVIEW.value:
        return attempt
    if attempt.status != ThesisAttemptStatus.ENROLLED.value:
        raise LifecycleError(
            "ATTEMPT_TRANSITION_INVALID",
            "status",
            "Only an enrolled attempt can enter review.",
        )
    before = {"status": attempt.status, "submitted_at": attempt.submitted_at}
    attempt.status = ThesisAttemptStatus.UNDER_REVIEW.value
    if attempt.submitted_at is None:
        attempt.submitted_at = at
    record_audit(
        session,
        action="enrollment.attempt.under_review",
        entity_type="thesis_attempt",
        entity_id=attempt.id,
        before=before,
        after={"status": attempt.status, "submitted_at": attempt.submitted_at},
    )
    _flush(session)
    return attempt


def approve_normal(
    session: Session,
    attempt_id: str,
    *,
    at: datetime,
    actor_user_id: str | None = None,
    request_id: str | None = None,
    ip_address: str | None = None,
) -> ThesisAttempt:
    """Approve the active version for defence normally, strictly before deadline."""

    attempt = _attempt(session, attempt_id)
    call = _call(session, attempt)
    if attempt.status != ThesisAttemptStatus.UNDER_REVIEW.value:
        raise LifecycleError(
            "ATTEMPT_TRANSITION_INVALID",
            "status",
            "Only an attempt under review can be approved for defence.",
        )
    if as_utc(at) >= as_utc(call.submission_deadline):
        raise LifecycleError(
            "APPROVAL_DEADLINE_PASSED",
            "submission_deadline",
            "The submission deadline has passed; normal approval is not allowed.",
        )
    before = {"status": attempt.status, "approved_at": attempt.approved_at}
    attempt.status = ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
    attempt.approved_at = at
    record_audit(
        session,
        action="enrollment.attempt.approved",
        entity_type="thesis_attempt",
        entity_id=attempt.id,
        actor_user_id=actor_user_id,
        request_id=request_id,
        ip_address=ip_address,
        before=before,
        after={
            "status": attempt.status,
            "approved_at": at,
            "submission_deadline": call.submission_deadline,
            "approval_kind": "NORMAL",
        },
    )
    _flush(session)
    return attempt


def _has_later_attempt(session: Session, attempt: ThesisAttempt) -> bool:
    rows = list(
        session.scalars(
            select(ThesisAttempt).where(
                ThesisAttempt.thesis_id == attempt.thesis_id,
                ThesisAttempt.term_id == attempt.term_id,
            )
        ).all()
    )
    target_created = as_utc(attempt.created_at)
    for row in rows:
        if row.id == attempt.id:
            continue
        created = as_utc(row.created_at)
        if created > target_created or (created == target_created and row.id > attempt.id):
            return True
    return False


def _record_id(value: object) -> str | None:
    if isinstance(value, dict):
        raw = value.get("id")
        return str(raw) if raw else None
    raw = getattr(value, "id", None)
    return str(raw) if raw else None


def _record_attempt_id(value: object) -> str | None:
    if isinstance(value, dict):
        raw = value.get("attempt_id")
        return str(raw) if raw else None
    raw = getattr(value, "attempt_id", None)
    return str(raw) if raw else None


def _reactivate_enrolment_for_exceptional(
    session: Session,
    attempt: ThesisAttempt,
    *,
    at: datetime,
    actor_user_id: str | None,
    request_id: str | None,
    ip_address: str | None,
) -> None:
    enrolment = session.get(TermEnrolment, attempt.term_enrolment_id)
    if enrolment is None or enrolment.status == TermEnrolmentStatus.ACTIVE.value:
        return
    if enrolment.status != TermEnrolmentStatus.EXPIRED.value:
        raise LifecycleError(
            "ATTEMPT_TRANSITION_INVALID",
            "term_enrolment",
            "The term enrolment is closed and cannot be reactivated.",
        )
    other = session.scalar(
        select(TermEnrolment.id)
        .where(
            TermEnrolment.student_id == enrolment.student_id,
            TermEnrolment.status == TermEnrolmentStatus.ACTIVE.value,
            TermEnrolment.id != enrolment.id,
        )
        .limit(1)
    )
    if other is not None:
        raise LifecycleError(
            "ACTIVE_TERM_ENROLMENT_EXISTS",
            "term_enrolment",
            "The student already has an active term enrolment.",
        )
    before = {
        "status": enrolment.status,
        "terminal_at": enrolment.terminal_at,
        "terminal_reason": enrolment.terminal_reason,
    }
    enrolment.status = TermEnrolmentStatus.ACTIVE.value
    enrolment.terminal_at = None
    enrolment.terminal_reason = None
    record_audit(
        session,
        action="term_enrolment.reactivated_on_exceptional_approval",
        entity_type="term_enrolment",
        entity_id=enrolment.id,
        actor_user_id=actor_user_id,
        request_id=request_id,
        ip_address=ip_address,
        before=before,
        after={
            "status": enrolment.status,
            "terminal_at": None,
            "terminal_reason": None,
            "attempt_id": attempt.id,
            "reactivated_at": at,
        },
    )
    outcome = session.scalar(
        select(ThesisTermOutcome).where(
            ThesisTermOutcome.thesis_id == enrolment.thesis_id,
            ThesisTermOutcome.term_id == enrolment.term_id,
        )
    )
    if outcome is not None and outcome.status == ThesisTermOutcomeStatus.NO_DEFENCE.value:
        before_outcome = {
            "status": outcome.status,
            "decided_at": outcome.decided_at,
            "reason": outcome.reason,
        }
        outcome.status = ThesisTermOutcomeStatus.PENDING.value
        outcome.decided_at = None
        outcome.actor_user_id = None
        outcome.reason = None
        record_audit(
            session,
            action="thesis_term_outcome.reopened_on_exceptional_approval",
            entity_type="thesis_term_outcome",
            entity_id=outcome.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            ip_address=ip_address,
            before=before_outcome,
            after={
                "status": outcome.status,
                "decided_at": None,
                "reason": None,
                "attempt_id": attempt.id,
                "reopened_at": at,
            },
        )


def approve_exceptional(
    session: Session,
    attempt_id: str,
    *,
    at: datetime,
    actor: Actor,
    reason: str,
    exceptional_record: object,
    request_id: str | None = None,
    ip_address: str | None = None,
    reconciliation_hook: ReconciliationHook | None = None,
) -> ThesisAttempt:
    """Approve by exceptional Academic Administration decision."""

    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise LifecycleError(
            "VALIDATION_ERROR",
            "reason",
            "A reason is required for exceptional approval.",
        )
    if (
        Role.VICEDEAN not in actor.roles
        or Permission.SUBMISSION_EXCEPTIONAL_APPROVAL not in actor.permissions
    ):
        raise LifecycleError(
            "NOT_AUTHORIZED",
            "actor",
            "Only the vice-dean can record an exceptional approval.",
        )
    record_id = _record_id(exceptional_record)
    if record_id is None:
        raise LifecycleError(
            "VALIDATION_ERROR",
            "exceptional_record",
            "An existing exceptional approval record is required.",
        )
    attempt = _attempt(session, attempt_id)
    record_attempt_id = _record_attempt_id(exceptional_record)
    if record_attempt_id is not None and record_attempt_id != attempt.id:
        raise LifecycleError(
            "VALIDATION_ERROR",
            "exceptional_record",
            "The exceptional approval record belongs to another attempt.",
        )
    call = _call(session, attempt)
    if attempt.status not in {
        ThesisAttemptStatus.UNDER_REVIEW.value,
        ThesisAttemptStatus.EXPIRED.value,
    }:
        raise LifecycleError(
            "ATTEMPT_TRANSITION_INVALID",
            "status",
            "Exceptional approval requires an under-review or expired attempt.",
        )
    if _has_later_attempt(session, attempt):
        raise LifecycleError(
            "EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS",
            "attempt",
            "A later attempt exists for this thesis and term; target that attempt instead.",
        )
    previous_status = attempt.status
    previous_eligible = attempt.additional_call_eligible_at
    attempt.status = ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
    attempt.approved_at = at
    if previous_status == ThesisAttemptStatus.EXPIRED.value:
        attempt.additional_call_eligible_at = None
        _reactivate_enrolment_for_exceptional(
            session,
            attempt,
            at=at,
            actor_user_id=actor.user_id,
            request_id=request_id,
            ip_address=ip_address,
        )
    record_audit(
        session,
        action="enrollment.attempt.exceptional_approved",
        entity_type="thesis_attempt",
        entity_id=attempt.id,
        actor_user_id=actor.user_id,
        request_id=request_id,
        ip_address=ip_address,
        reason=clean_reason,
        before={
            "status": previous_status,
            "additional_call_eligible_at": previous_eligible,
        },
        after={
            "status": attempt.status,
            "approved_at": at,
            "approval_kind": "EXCEPTIONAL",
            "exceptional_record_id": record_id,
            "submission_deadline": call.submission_deadline,
            "deadline_override": as_utc(at) >= as_utc(call.submission_deadline),
            "previous_status": previous_status,
            "reason": clean_reason,
            "additional_call_eligible_at": attempt.additional_call_eligible_at,
        },
    )
    _flush(session)
    if previous_status == ThesisAttemptStatus.EXPIRED.value and reconciliation_hook is not None:
        reconciliation_hook(session, attempt)
    return attempt


def mark_defended(
    session: Session,
    attempt_id: str,
    *,
    at: datetime,
    actor_user_id: str | None = None,
    request_id: str | None = None,
    ip_address: str | None = None,
) -> ThesisAttempt:
    """Phase 4 hook: record that the defence act was held."""

    attempt = _attempt(session, attempt_id)
    if attempt.status != ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value:
        raise LifecycleError(
            "ATTEMPT_TRANSITION_INVALID",
            "status",
            "Only an approved-for-defence attempt can be marked defended.",
        )
    before = {"status": attempt.status}
    attempt.status = ThesisAttemptStatus.DEFENDED.value
    attempt.defended_at = at
    record_audit(
        session,
        action="enrollment.attempt.defended",
        entity_type="thesis_attempt",
        entity_id=attempt.id,
        actor_user_id=actor_user_id,
        request_id=request_id,
        ip_address=ip_address,
        before=before,
        after={"status": attempt.status, "defended_at": at},
    )
    _flush(session)
    return attempt


def _close_term_enrolment(
    session: Session,
    enrolment: TermEnrolment,
    *,
    at: datetime,
    reason: str,
    actor_user_id: str | None,
    request_id: str | None,
) -> None:
    if enrolment.status != TermEnrolmentStatus.ACTIVE.value:
        return
    before = {"status": enrolment.status}
    enrolment.status = TermEnrolmentStatus.CLOSED.value
    enrolment.terminal_at = at
    enrolment.terminal_reason = reason
    record_audit(
        session,
        action="term_enrolment.closed",
        entity_type="term_enrolment",
        entity_id=enrolment.id,
        actor_user_id=actor_user_id,
        request_id=request_id,
        before=before,
        after={
            "status": enrolment.status,
            "terminal_at": at,
            "terminal_reason": reason,
        },
    )


def close_after_result(
    session: Session,
    attempt_id: str,
    *,
    at: datetime,
    reason: str,
    actor_user_id: str | None = None,
    request_id: str | None = None,
    ip_address: str | None = None,
) -> ThesisAttempt:
    """Phase 4 hook: close an attempt after result consolidation/window end."""

    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise LifecycleError(
            "VALIDATION_ERROR",
            "reason",
            "A reason is required to close an attempt after result.",
        )
    attempt = _attempt(session, attempt_id)
    if attempt.status not in {
        ThesisAttemptStatus.DEFENDED.value,
        ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value,
    }:
        raise LifecycleError(
            "ATTEMPT_TRANSITION_INVALID",
            "status",
            "Only a defended or approved attempt can be closed by the result hook.",
        )
    before = {"status": attempt.status}
    attempt.status = ThesisAttemptStatus.CLOSED.value
    attempt.closed_at = at
    attempt.close_reason = clean_reason
    record_audit(
        session,
        action="enrollment.attempt.closed",
        entity_type="thesis_attempt",
        entity_id=attempt.id,
        actor_user_id=actor_user_id,
        request_id=request_id,
        ip_address=ip_address,
        reason=clean_reason,
        before=before,
        after={
            "status": attempt.status,
            "closed_at": at,
            "close_reason": clean_reason,
        },
    )
    _flush(session)
    remaining = session.scalar(
        select(ThesisAttempt.id)
        .where(
            ThesisAttempt.term_enrolment_id == attempt.term_enrolment_id,
            ThesisAttempt.id != attempt.id,
            ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
        )
        .limit(1)
    )
    if remaining is None:
        enrolment = session.get(TermEnrolment, attempt.term_enrolment_id)
        if enrolment is not None and not additional_opportunity_remaining(
            session,
            enrolment,
            now=at,
        ):
            _close_term_enrolment(
                session,
                enrolment,
                at=at,
                reason=clean_reason,
                actor_user_id=actor_user_id,
                request_id=request_id,
            )
            _flush(session)
    return attempt


def _additional_call(session: Session, term_id: str) -> DefenceCall | None:
    return session.scalar(
        select(DefenceCall)
        .where(
            DefenceCall.term_id == term_id,
            DefenceCall.kind == DefenceCallKind.ADDITIONAL.value,
        )
        .order_by(DefenceCall.created_at, DefenceCall.id)
        .limit(1)
    )


def _ordinary_call(session: Session, term_id: str) -> DefenceCall | None:
    return session.scalar(
        select(DefenceCall)
        .where(
            DefenceCall.term_id == term_id,
            DefenceCall.kind == DefenceCallKind.ORDINARY.value,
        )
        .order_by(DefenceCall.created_at, DefenceCall.id)
        .limit(1)
    )


def _additional_attempt(
    session: Session,
    enrolment: TermEnrolment,
    additional: DefenceCall,
) -> ThesisAttempt | None:
    return session.scalar(
        select(ThesisAttempt).where(
            ThesisAttempt.term_enrolment_id == enrolment.id,
            ThesisAttempt.call_id == additional.id,
        )
    )


def additional_opportunity_remaining(
    session: Session,
    enrolment: TermEnrolment,
    *,
    now: datetime,
) -> bool:
    additional = _additional_call(session, enrolment.term_id)
    if additional is None:
        return False
    additional_attempt = _additional_attempt(session, enrolment, additional)
    if additional_attempt is not None:
        return additional_attempt.status in ACTIVE_ATTEMPT_STATUSES
    if additional.status != RecordStatus.ACTIVE.value:
        return False
    return as_utc(additional.enrolment_closes_at) > as_utc(now)


def effective_opportunity_close(
    session: Session,
    enrolment: TermEnrolment,
    *,
    now: datetime,
) -> datetime | None:
    """Return the effective close instant when no opportunity remains."""

    active_exists = session.scalar(
        select(ThesisAttempt.id)
        .where(
            ThesisAttempt.term_enrolment_id == enrolment.id,
            ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
        )
        .limit(1)
    )
    if active_exists is not None:
        return None
    additional = _additional_call(session, enrolment.term_id)
    if additional is not None:
        additional_attempt = _additional_attempt(session, enrolment, additional)
        if additional_attempt is not None:
            if additional_attempt.status in ACTIVE_ATTEMPT_STATUSES:
                return None
            return as_utc(additional.submission_deadline)
        if additional.status == RecordStatus.ACTIVE.value and as_utc(
            additional.enrolment_closes_at
        ) > as_utc(now):
            return None
        ordinary = _ordinary_call(session, enrolment.term_id)
        if ordinary is not None and additional.status == RecordStatus.ACTIVE.value:
            return max(
                as_utc(ordinary.submission_deadline),
                as_utc(additional.enrolment_closes_at),
            )
        if ordinary is not None:
            return as_utc(ordinary.submission_deadline)
        return as_utc(additional.enrolment_closes_at)
    ordinary = _ordinary_call(session, enrolment.term_id)
    if ordinary is not None:
        return as_utc(ordinary.submission_deadline)
    return as_utc(now)


def _ever_approved_or_defended(session: Session, enrolment_id: str) -> bool:
    row = session.scalar(
        select(ThesisAttempt.id)
        .where(
            ThesisAttempt.term_enrolment_id == enrolment_id,
            (
                ThesisAttempt.approved_at.is_not(None)
                | ThesisAttempt.status.in_(
                    (
                        ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value,
                        ThesisAttemptStatus.DEFENDED.value,
                    )
                )
            ),
        )
        .limit(1)
    )
    return row is not None


def _ensure_outcome_for_enrolment(
    session: Session,
    enrolment: TermEnrolment,
) -> ThesisTermOutcome:
    outcome = session.scalar(
        select(ThesisTermOutcome).where(
            ThesisTermOutcome.thesis_id == enrolment.thesis_id,
            ThesisTermOutcome.term_id == enrolment.term_id,
        )
    )
    if outcome is None:
        outcome = ThesisTermOutcome(
            thesis_id=enrolment.thesis_id,
            term_id=enrolment.term_id,
            term_enrolment_id=enrolment.id,
            status=ThesisTermOutcomeStatus.PENDING.value,
        )
        session.add(outcome)
        _flush(session)
    elif outcome.term_enrolment_id is None:
        outcome.term_enrolment_id = enrolment.id
    return outcome


def finalize_enrolment_after_deadline(
    session: Session,
    enrolment: TermEnrolment,
    *,
    now: datetime,
    effective_at: datetime | None = None,
    actor_user_id: str | None = None,
    request_id: str | None = None,
) -> bool:
    """Expire an ACTIVE enrollment whose final opportunity has closed."""

    if enrolment.status != TermEnrolmentStatus.ACTIVE.value:
        return False
    if additional_opportunity_remaining(session, enrolment, now=now):
        return False
    remaining_active = session.scalar(
        select(ThesisAttempt.id)
        .where(
            ThesisAttempt.term_enrolment_id == enrolment.id,
            ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
        )
        .limit(1)
    )
    if remaining_active is not None:
        return False
    close_at = (
        as_utc(effective_at)
        if effective_at is not None
        else effective_opportunity_close(session, enrolment, now=now)
    )
    if close_at is None:
        close_at = as_utc(now)
    before = {"status": enrolment.status}
    enrolment.status = TermEnrolmentStatus.EXPIRED.value
    enrolment.terminal_at = close_at
    enrolment.terminal_reason = "DEADLINE_EXHAUSTED"
    record_audit(
        session,
        action="term_enrolment.expired",
        entity_type="term_enrolment",
        entity_id=enrolment.id,
        actor_user_id=actor_user_id,
        request_id=request_id,
        before=before,
        after={
            "status": enrolment.status,
            "terminal_at": close_at,
            "terminal_reason": enrolment.terminal_reason,
        },
    )
    outcome = _ensure_outcome_for_enrolment(session, enrolment)
    if outcome.status == ThesisTermOutcomeStatus.PENDING.value and not _ever_approved_or_defended(
        session, enrolment.id
    ):
        before_outcome = {"status": outcome.status}
        outcome.status = ThesisTermOutcomeStatus.NO_DEFENCE.value
        outcome.decided_at = close_at
        outcome.actor_user_id = None
        outcome.reason = "NO_DEFENCE_AT_DEADLINE"
        record_audit(
            session,
            action="thesis_term_outcome.no_defence",
            entity_type="thesis_term_outcome",
            entity_id=outcome.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            before=before_outcome,
            after={
                "status": outcome.status,
                "decided_at": close_at,
                "reason": outcome.reason,
            },
        )
    _flush(session)
    return True


def cancel_active_appointments(
    session: Session,
    attempt: ThesisAttempt,
    *,
    now: datetime,
    reason: str,
    actor_user_id: str | None = None,
    request_id: str | None = None,
) -> list[str]:
    appointments = list(
        session.scalars(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == attempt.id,
                DefenceAppointment.state.in_(_ACTIVE_APPOINTMENT_STATES),
            )
        ).all()
    )
    cancelled: list[str] = []
    for appointment in appointments:
        before = {"state": appointment.state}
        was_confirmed = appointment.state == DefenceAppointmentState.CONFIRMED.value
        appointment.state = DefenceAppointmentState.CANCELLED.value
        appointment.cancelled_by_user_id = actor_user_id
        appointment.cancelled_at = now
        appointment.cancel_reason = reason
        appointment.updated_at = now
        if was_confirmed:
            scheduling_calendar.record_defence_calendar_change(
                session,
                attempt_id=appointment.attempt_id,
                appointment_id=appointment.id,
                changed_at=now,
            )
        cancelled.append(appointment.id)
        record_audit(
            session,
            action="defence.appointment.cancelled_on_expiry",
            entity_type="defence_appointment",
            entity_id=appointment.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            reason=reason,
            before=before,
            after={
                "state": appointment.state,
                "cancelled_at": now,
                "cancel_reason": reason,
                "attempt_id": attempt.id,
            },
        )
    if appointments:
        _flush(session)
    return cancelled


def expire_attempt(
    session: Session,
    attempt: ThesisAttempt,
    *,
    call: DefenceCall,
    effective_at: datetime,
    now: datetime,
    expiry_reason: str = "SUBMISSION_DEADLINE_PASSED",
    appointment_cancel_reason: str = "SUBMISSION_DEADLINE_EXPIRED",
    emit_notifications: bool = True,
    notification_hook: NotificationHook | None = None,
    request_id: str | None = None,
) -> bool:
    """Expire an ENROLLED/UNDER_REVIEW attempt idempotently."""

    if attempt.status not in {
        ThesisAttemptStatus.ENROLLED.value,
        ThesisAttemptStatus.UNDER_REVIEW.value,
    }:
        return False
    previous_status = attempt.status
    attempt.status = ThesisAttemptStatus.EXPIRED.value
    attempt.expired_at = effective_at
    attempt.expiry_reason = expiry_reason
    is_ordinary = call.kind == DefenceCallKind.ORDINARY.value
    previous_eligible = attempt.additional_call_eligible_at
    if is_ordinary:
        attempt.additional_call_eligible_at = as_utc(effective_at)
    _flush(session)
    cancelled_ids = cancel_active_appointments(
        session,
        attempt,
        now=now,
        reason=appointment_cancel_reason,
        request_id=request_id,
    )
    record_audit(
        session,
        action="enrollment.attempt.expired",
        entity_type="thesis_attempt",
        entity_id=attempt.id,
        request_id=request_id,
        before={
            "status": previous_status,
            "additional_call_eligible_at": previous_eligible,
        },
        after={
            "status": attempt.status,
            "prior_status": previous_status,
            "expired_at": effective_at,
            "expiry_reason": expiry_reason,
            "call_kind": call.kind,
            "ordinary": is_ordinary,
            "additional_call_eligible_at": attempt.additional_call_eligible_at,
            "cancelled_appointment_ids": cancelled_ids,
        },
    )
    _flush(session)
    if emit_notifications and notification_hook is not None:
        notification_hook(
            session,
            attempt,
            cancelled_ids,
            effective_at,
            now,
            request_id,
        )
    enrolment = session.get(TermEnrolment, attempt.term_enrolment_id)
    if enrolment is not None:
        finalize_enrolment_after_deadline(
            session,
            enrolment,
            now=now,
            request_id=request_id,
        )
    return True


def close_term_enrolment_for_correction(
    session: Session,
    enrolment: TermEnrolment,
    *,
    now: datetime,
    reason: str,
    actor_user_id: str | None,
    request_id: str | None,
) -> list[str]:
    """Cancel child attempts and terminalize an enrollment for correction."""

    attempts = list(
        session.scalars(
            select(ThesisAttempt).where(
                ThesisAttempt.term_enrolment_id == enrolment.id,
                ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
            )
        ).all()
    )
    cancelled_ids: list[str] = []
    for attempt in attempts:
        before = {
            "status": attempt.status,
            "term_enrolment_id": attempt.term_enrolment_id,
        }
        attempt.status = ThesisAttemptStatus.CANCELLED.value
        attempt.cancelled_at = now
        attempt.cancellation_reason = reason
        cancelled_ids.append(attempt.id)
        record_audit(
            session,
            action="enrollment.attempt.cancelled_by_enrolment_correction",
            entity_type="thesis_attempt",
            entity_id=attempt.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            reason=reason,
            before=before,
            after={
                "status": attempt.status,
                "cancelled_at": now,
                "cancellation_reason": reason,
                "term_enrolment_id": enrolment.id,
            },
        )
    enrolment.status = TermEnrolmentStatus.CANCELLED.value
    enrolment.terminal_at = now
    enrolment.terminal_reason = reason
    _flush(session)
    return cancelled_ids


def record_administrative_exception(
    session: Session,
    attempt_id: str,
    *,
    at: datetime,
    reason: str,
    actor_user_id: str,
    request_id: str | None = None,
    ip_address: str | None = None,
) -> ThesisTermOutcome:
    """Internal privileged hook: record ADMINISTRATIVE_EXCEPTION on an outcome."""

    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise LifecycleError(
            "VALIDATION_ERROR",
            "reason",
            "A reason is required for an administrative exception outcome.",
        )
    attempt = _attempt(session, attempt_id)
    outcome = session.scalar(
        select(ThesisTermOutcome).where(
            ThesisTermOutcome.thesis_id == attempt.thesis_id,
            ThesisTermOutcome.term_id == attempt.term_id,
        )
    )
    if outcome is not None and outcome.status == ThesisTermOutcomeStatus.EVALUATED.value:
        raise LifecycleError(
            "ATTEMPT_TRANSITION_INVALID",
            "status",
            "An evaluated term outcome cannot be changed to an administrative exception.",
        )
    if outcome is None:
        before = None
        outcome = ThesisTermOutcome(
            thesis_id=attempt.thesis_id,
            term_id=attempt.term_id,
            term_enrolment_id=attempt.term_enrolment_id,
            status=ThesisTermOutcomeStatus.ADMINISTRATIVE_EXCEPTION.value,
            reason=clean_reason,
            source_attempt_id=attempt.id,
            decided_at=at,
            actor_user_id=actor_user_id,
        )
        session.add(outcome)
    else:
        before = {
            "status": outcome.status,
            "reason": outcome.reason,
            "decided_at": outcome.decided_at,
            "actor_user_id": outcome.actor_user_id,
        }
        if outcome.term_enrolment_id is None:
            outcome.term_enrolment_id = attempt.term_enrolment_id
        outcome.status = ThesisTermOutcomeStatus.ADMINISTRATIVE_EXCEPTION.value
        outcome.reason = clean_reason
        outcome.decided_at = at
        outcome.actor_user_id = actor_user_id
    _flush(session)
    record_audit(
        session,
        action="thesis_term_outcome.administrative_exception",
        entity_type="thesis_term_outcome",
        entity_id=outcome.id,
        actor_user_id=actor_user_id,
        request_id=request_id,
        ip_address=ip_address,
        reason=clean_reason,
        before=before,
        after={
            "status": outcome.status,
            "reason": outcome.reason,
            "decided_at": outcome.decided_at,
            "actor_user_id": outcome.actor_user_id,
            "attempt_id": attempt.id,
        },
    )
    _flush(session)
    return outcome


def now_utc() -> datetime:
    """Expose the shared clock for callers building lifecycle timestamps."""

    return utc_now()


__all__ = [
    "AttemptLifecycleNotifications",
    "LifecycleError",
    "NotificationHook",
    "ReconciliationHook",
    "SCHEDULABLE_ATTEMPT_STATUSES",
    "additional_opportunity_remaining",
    "approve_exceptional",
    "approve_normal",
    "cancel_active_appointments",
    "close_after_result",
    "close_term_enrolment_for_correction",
    "effective_opportunity_close",
    "expire_attempt",
    "finalize_enrolment_after_deadline",
    "mark_defended",
    "mark_under_review",
    "now_utc",
    "record_administrative_exception",
]
