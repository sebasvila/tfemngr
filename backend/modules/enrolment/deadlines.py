"""Q-012 deadline evaluation, expiry worker, and bounded backfill helpers."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.modules.admin.models import FoundationSetting
from backend.modules.audit.service import record_audit
from backend.modules.enrolment.lifecycle import (
    AttemptLifecycleNotifications,
    LifecycleError,
    additional_opportunity_remaining,
    effective_opportunity_close,
    expire_attempt,
    finalize_enrolment_after_deadline,
)
from backend.modules.enrolment.models import (
    ACTIVE_ATTEMPT_STATUSES,
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.reference.models import DefenceCall, Term
from backend.modules.scheduling.models import DefenceAppointment
from backend.platform.db import Database
from backend.shared.domain import (
    DefenceAppointmentState,
    DefenceCallKind,
    RecordStatus,
    TermEnrolmentStatus,
    ThesisAttemptStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.time import as_utc, utc_now

logger = logging.getLogger(__name__)

DEADLINE_CUTOVER_KEY = "phase3.deadline_cutover_at"
DUE_ATTEMPT_STATUSES = (
    ThesisAttemptStatus.ENROLLED.value,
    ThesisAttemptStatus.UNDER_REVIEW.value,
)
_ACTIVE_APPOINTMENT_STATES = (
    DefenceAppointmentState.PROVISIONAL.value,
    DefenceAppointmentState.CONFIRMED.value,
)


@dataclass(frozen=True)
class DueAttempt:
    attempt_id: str
    term_enrolment_id: str
    student_id: str
    thesis_id: str
    term_id: str
    term_code: str
    call_id: str
    call_code: str
    call_kind: str
    deadline: datetime
    prior_status: str


@dataclass(frozen=True)
class DueEnrolment:
    enrolment_id: str
    student_id: str
    thesis_id: str
    term_id: str
    term_code: str
    prior_status: str
    effective_close: datetime


@dataclass(frozen=True)
class DeadlinePlan:
    cutover: datetime
    attempts: list[DueAttempt] = field(default_factory=list)
    enrolments: list[DueEnrolment] = field(default_factory=list)


@dataclass(frozen=True)
class DeadlineRunSummary:
    cutover: datetime | None
    processed_attempts: int = 0
    processed_enrolments: int = 0
    cancelled_appointments: int = 0
    skipped: int = 0
    expired_attempt_ids: list[str] = field(default_factory=list)
    expired_enrolment_ids: list[str] = field(default_factory=list)
    cancelled_appointment_ids: list[str] = field(default_factory=list)


def read_deadline_cutover(session: Session) -> datetime | None:
    """Read the durable deployment cutover; missing/invalid skips processing."""

    setting = session.scalar(
        select(FoundationSetting).where(FoundationSetting.key == DEADLINE_CUTOVER_KEY)
    )
    if setting is None:
        logger.error(
            "deadline cutover setting is missing; skipping deadline processing",
            extra={"setting": DEADLINE_CUTOVER_KEY},
        )
        return None
    try:
        value = datetime.fromisoformat(setting.value.strip())
    except ValueError:
        logger.error(
            "deadline cutover setting is invalid; skipping deadline processing",
            extra={"setting": DEADLINE_CUTOVER_KEY, "value": setting.value},
        )
        return None
    if value.tzinfo is None:
        logger.error(
            "deadline cutover setting is not timezone-aware; skipping deadline processing",
            extra={"setting": DEADLINE_CUTOVER_KEY, "value": setting.value},
        )
        return None
    return as_utc(value)


def _call_filters(
    *,
    call_code: str | None,
    term_code: str | None,
) -> list[Any]:
    conditions: list[Any] = []
    if call_code is not None:
        conditions.append(DefenceCall.code == call_code)
    if term_code is not None:
        conditions.append(Term.code == term_code)
    return conditions


def _load_due_attempts(
    session: Session,
    *,
    lower: datetime,
    lower_inclusive: bool,
    upper: datetime,
    call_code: str | None,
    term_code: str | None,
) -> list[DueAttempt]:
    deadline = DefenceCall.submission_deadline
    lower_condition = deadline >= lower if lower_inclusive else deadline < lower
    conditions = [
        ThesisAttempt.status.in_(DUE_ATTEMPT_STATUSES),
        deadline <= upper,
        lower_condition,
        *_call_filters(call_code=call_code, term_code=term_code),
    ]
    rows = session.execute(
        select(ThesisAttempt, DefenceCall, Term)
        .join(DefenceCall, DefenceCall.id == ThesisAttempt.call_id)
        .join(Term, Term.id == DefenceCall.term_id)
        .where(*conditions)
        .order_by(DefenceCall.submission_deadline, ThesisAttempt.id)
    ).all()
    return [
        DueAttempt(
            attempt_id=attempt.id,
            term_enrolment_id=attempt.term_enrolment_id,
            student_id=attempt.student_id,
            thesis_id=attempt.thesis_id,
            term_id=call.term_id,
            term_code=term.code,
            call_id=call.id,
            call_code=call.code,
            call_kind=call.kind,
            deadline=as_utc(call.submission_deadline),
            prior_status=attempt.status,
        )
        for attempt, call, term in rows
    ]


def _active_attempt_exists_clause() -> Any:
    return (
        select(ThesisAttempt.id)
        .where(
            ThesisAttempt.term_enrolment_id == TermEnrolment.id,
            ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
        )
        .exists()
    )


def _load_due_enrolments(
    session: Session,
    *,
    lower: datetime,
    lower_inclusive: bool,
    upper: datetime,
    eval_now: datetime,
    call_code: str | None,
    term_code: str | None,
) -> list[DueEnrolment]:
    conditions: list[Any] = [
        TermEnrolment.status == TermEnrolmentStatus.ACTIVE.value,
        ~_active_attempt_exists_clause(),
    ]
    if term_code is not None:
        conditions.append(Term.code == term_code)
    if call_code is not None:
        conditions.append(
            select(DefenceCall.id)
            .where(DefenceCall.term_id == TermEnrolment.term_id, DefenceCall.code == call_code)
            .exists()
        )
    candidates = list(
        session.scalars(
            select(TermEnrolment)
            .join(Term, Term.id == TermEnrolment.term_id)
            .where(*conditions)
            .order_by(TermEnrolment.created_at, TermEnrolment.id)
        ).all()
    )
    due: list[DueEnrolment] = []
    for enrolment in candidates:
        if additional_opportunity_remaining(session, enrolment, now=eval_now):
            continue
        close_at = effective_opportunity_close(session, enrolment, now=eval_now)
        if close_at is None:
            continue
        if lower_inclusive:
            if close_at < lower:
                continue
        elif close_at >= lower:
            continue
        if close_at > upper:
            continue
        term = session.get(Term, enrolment.term_id)
        due.append(
            DueEnrolment(
                enrolment_id=enrolment.id,
                student_id=enrolment.student_id,
                thesis_id=enrolment.thesis_id,
                term_id=enrolment.term_id,
                term_code=term.code if term is not None else "",
                prior_status=enrolment.status,
                effective_close=as_utc(close_at),
            )
        )
    due.sort(key=lambda item: (item.effective_close, item.enrolment_id))
    return due


def build_deadline_plan(
    session: Session,
    *,
    cutover: datetime,
    lower_inclusive: bool,
    upper: datetime,
    eval_now: datetime,
    limit: int,
    call_code: str | None = None,
    term_code: str | None = None,
) -> DeadlinePlan:
    """Select due attempts/opportunities in deterministic bounded order."""

    attempts = _load_due_attempts(
        session,
        lower=cutover,
        lower_inclusive=lower_inclusive,
        upper=upper,
        call_code=call_code,
        term_code=term_code,
    )
    enrolments = _load_due_enrolments(
        session,
        lower=cutover,
        lower_inclusive=lower_inclusive,
        upper=upper,
        eval_now=eval_now,
        call_code=call_code,
        term_code=term_code,
    )
    combined: list[tuple[datetime, str, str, DueAttempt | DueEnrolment]] = []
    for attempt in attempts:
        combined.append((attempt.deadline, attempt.attempt_id, "attempt", attempt))
    for enrolment in enrolments:
        combined.append((enrolment.effective_close, enrolment.enrolment_id, "enrolment", enrolment))
    combined.sort(key=lambda row: (row[0], row[1]))
    selected = combined[:limit]
    selected_attempts: list[DueAttempt] = []
    selected_enrolments: list[DueEnrolment] = []
    for _, _, kind, selected_item in selected:
        if kind == "attempt":
            assert isinstance(selected_item, DueAttempt)
            selected_attempts.append(selected_item)
        else:
            assert isinstance(selected_item, DueEnrolment)
            selected_enrolments.append(selected_item)
    return DeadlinePlan(
        cutover=cutover,
        attempts=selected_attempts,
        enrolments=selected_enrolments,
    )


def _active_appointments(
    session: Session,
    attempt_id: str,
) -> list[DefenceAppointment]:
    return list(
        session.scalars(
            select(DefenceAppointment)
            .where(
                DefenceAppointment.attempt_id == attempt_id,
                DefenceAppointment.state.in_(_ACTIVE_APPOINTMENT_STATES),
            )
            .order_by(DefenceAppointment.id)
        ).all()
    )


def _planned_enrollment_after_attempt(
    session: Session,
    attempt: ThesisAttempt,
    call: DefenceCall,
    *,
    eval_now: datetime,
) -> dict[str, object] | None:
    enrolment = session.get(TermEnrolment, attempt.term_enrolment_id)
    if enrolment is None or enrolment.status != TermEnrolmentStatus.ACTIVE.value:
        return None
    other_active = session.scalar(
        select(ThesisAttempt.id)
        .where(
            ThesisAttempt.term_enrolment_id == enrolment.id,
            ThesisAttempt.id != attempt.id,
            ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
        )
        .limit(1)
    )
    if other_active is not None:
        return {
            "enrolment_id": enrolment.id,
            "planned_status": TermEnrolmentStatus.ACTIVE.value,
            "reason": "OTHER_ACTIVE_ATTEMPT",
        }
    ordinary = session.scalar(
        select(DefenceCall)
        .where(
            DefenceCall.term_id == enrolment.term_id,
            DefenceCall.kind == DefenceCallKind.ORDINARY.value,
        )
        .order_by(DefenceCall.created_at, DefenceCall.id)
        .limit(1)
    )
    additional = session.scalar(
        select(DefenceCall)
        .where(
            DefenceCall.term_id == enrolment.term_id,
            DefenceCall.kind == DefenceCallKind.ADDITIONAL.value,
        )
        .order_by(DefenceCall.created_at, DefenceCall.id)
        .limit(1)
    )
    close_at: datetime | None = None
    if additional is not None:
        additional_attempt = session.scalar(
            select(ThesisAttempt).where(
                ThesisAttempt.term_enrolment_id == enrolment.id,
                ThesisAttempt.call_id == additional.id,
            )
        )
        if additional_attempt is not None and additional_attempt.id != attempt.id:
            if additional_attempt.status in ACTIVE_ATTEMPT_STATUSES:
                return {
                    "enrolment_id": enrolment.id,
                    "planned_status": TermEnrolmentStatus.ACTIVE.value,
                    "reason": "ADDITIONAL_ATTEMPT_ACTIVE",
                }
            close_at = as_utc(additional.submission_deadline)
        elif additional_attempt is not None and additional_attempt.id == attempt.id:
            close_at = as_utc(additional.submission_deadline)
        else:
            if additional.status == RecordStatus.ACTIVE.value and as_utc(
                additional.enrolment_closes_at
            ) > as_utc(eval_now):
                return {
                    "enrolment_id": enrolment.id,
                    "planned_status": TermEnrolmentStatus.ACTIVE.value,
                    "reason": "ADDITIONAL_OPPORTUNITY_REMAINS",
                }
            instants = [as_utc(additional.enrolment_closes_at)]
            if ordinary is not None:
                instants.append(as_utc(ordinary.submission_deadline))
            close_at = max(instants)
    elif ordinary is not None:
        close_at = as_utc(ordinary.submission_deadline)
    else:
        close_at = as_utc(eval_now)
    if call.kind == DefenceCallKind.ADDITIONAL.value:
        close_at = as_utc(call.submission_deadline)
    outcome = session.scalar(
        select(ThesisTermOutcome).where(
            ThesisTermOutcome.thesis_id == enrolment.thesis_id,
            ThesisTermOutcome.term_id == enrolment.term_id,
        )
    )
    planned_outcome: str | None = None
    if outcome is not None and outcome.status == ThesisTermOutcomeStatus.PENDING.value:
        approved = session.scalar(
            select(ThesisAttempt.id)
            .where(
                ThesisAttempt.term_enrolment_id == enrolment.id,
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
        if approved is None:
            planned_outcome = ThesisTermOutcomeStatus.NO_DEFENCE.value
    return {
        "enrolment_id": enrolment.id,
        "planned_status": TermEnrolmentStatus.EXPIRED.value,
        "terminal_at": close_at.isoformat(),
        "terminal_reason": "DEADLINE_EXHAUSTED",
        "planned_outcome_status": planned_outcome,
    }


def _planned_outcome_for_enrolment(
    session: Session,
    enrolment: TermEnrolment,
) -> str | None:
    outcome = session.scalar(
        select(ThesisTermOutcome).where(
            ThesisTermOutcome.thesis_id == enrolment.thesis_id,
            ThesisTermOutcome.term_id == enrolment.term_id,
        )
    )
    if outcome is None or outcome.status != ThesisTermOutcomeStatus.PENDING.value:
        return None
    approved = session.scalar(
        select(ThesisAttempt.id)
        .where(
            ThesisAttempt.term_enrolment_id == enrolment.id,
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
    return ThesisTermOutcomeStatus.NO_DEFENCE.value if approved is None else None


def _attempt_plan_report(
    session: Session,
    item: DueAttempt,
    *,
    eval_now: datetime,
) -> dict[str, object]:
    attempt = session.get(ThesisAttempt, item.attempt_id)
    call = session.get(DefenceCall, item.call_id)
    appointments = _active_appointments(session, item.attempt_id)
    report: dict[str, object] = {
        "attempt_id": item.attempt_id,
        "term_enrolment_id": item.term_enrolment_id,
        "student_id": item.student_id,
        "thesis_id": item.thesis_id,
        "term_id": item.term_id,
        "term_code": item.term_code,
        "call_id": item.call_id,
        "call_code": item.call_code,
        "call_kind": item.call_kind,
        "deadline": item.deadline.isoformat(),
        "prior_status": item.prior_status,
        "planned_status": ThesisAttemptStatus.EXPIRED.value,
        "expiry_reason": "SUBMISSION_DEADLINE_PASSED",
        "additional_call_eligible_at": (
            item.deadline.isoformat() if item.call_kind == DefenceCallKind.ORDINARY.value else None
        ),
        "cancelled_appointment_ids": [appointment.id for appointment in appointments],
        "appointment_cancel_reason": "SUBMISSION_DEADLINE_EXPIRED",
    }
    if attempt is not None and call is not None:
        report["planned_enrollment"] = _planned_enrollment_after_attempt(
            session,
            attempt,
            call,
            eval_now=eval_now,
        )
    return report


def _enrolment_plan_report(
    session: Session,
    item: DueEnrolment,
) -> dict[str, object]:
    enrolment = session.get(TermEnrolment, item.enrolment_id)
    return {
        "enrolment_id": item.enrolment_id,
        "student_id": item.student_id,
        "thesis_id": item.thesis_id,
        "term_id": item.term_id,
        "term_code": item.term_code,
        "prior_status": item.prior_status,
        "planned_status": TermEnrolmentStatus.EXPIRED.value,
        "terminal_at": item.effective_close.isoformat(),
        "terminal_reason": "DEADLINE_EXHAUSTED",
        "planned_outcome_status": (
            _planned_outcome_for_enrolment(session, enrolment) if enrolment is not None else None
        ),
    }


def _plan_report(
    session: Session,
    plan: DeadlinePlan,
    *,
    eval_now: datetime,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    attempts = [_attempt_plan_report(session, item, eval_now=eval_now) for item in plan.attempts]
    enrolments = [_enrolment_plan_report(session, item) for item in plan.enrolments]
    return attempts, enrolments


class EnrollmentDeadlineWorker:
    """Expire due attempts and exhausted term enrolments in bounded batches."""

    def __init__(
        self,
        database: Database,
        *,
        batch_size: int = 100,
        clock: Callable[[], datetime] = utc_now,
        notifications: AttemptLifecycleNotifications | None = None,
    ) -> None:
        self.database = database
        self.batch_size = max(1, min(batch_size, 1000))
        self.clock = clock
        self.notifications = notifications or AttemptLifecycleNotifications()

    def process_once(self, *, now: datetime | None = None) -> DeadlineRunSummary:
        current = as_utc(now) if now is not None else as_utc(self.clock())
        with self.database.read_session() as session:
            cutover = read_deadline_cutover(session)
            if cutover is None:
                return DeadlineRunSummary(cutover=None)
            plan = build_deadline_plan(
                session,
                cutover=cutover,
                lower_inclusive=True,
                upper=current,
                eval_now=current,
                limit=self.batch_size,
            )
        processed_attempts = 0
        processed_enrolments = 0
        cancelled_appointments = 0
        skipped = 0
        expired_attempt_ids: list[str] = []
        expired_enrolment_ids: list[str] = []
        cancelled_appointment_ids: list[str] = []
        for attempt_item in plan.attempts:
            try:
                with self.database.write_session() as session:
                    attempt = session.get(ThesisAttempt, attempt_item.attempt_id)
                    if attempt is None or attempt.status not in DUE_ATTEMPT_STATUSES:
                        skipped += 1
                        continue
                    call = session.get(DefenceCall, attempt.call_id)
                    if call is None:
                        skipped += 1
                        continue
                    deadline = as_utc(call.submission_deadline)
                    if deadline < cutover or deadline > current:
                        skipped += 1
                        continue
                    active_appointments = _active_appointments(session, attempt.id)
                    enrolment = session.get(TermEnrolment, attempt.term_enrolment_id)
                    enrolment_was_active = (
                        enrolment is not None
                        and enrolment.status == TermEnrolmentStatus.ACTIVE.value
                    )
                    changed = expire_attempt(
                        session,
                        attempt,
                        call=call,
                        effective_at=deadline,
                        now=current,
                        expiry_reason="SUBMISSION_DEADLINE_PASSED",
                        appointment_cancel_reason="SUBMISSION_DEADLINE_EXPIRED",
                        notification_hook=self.notifications.on_attempt_expired,
                    )
                    if changed:
                        processed_attempts += 1
                        expired_attempt_ids.append(attempt.id)
                        cancelled_appointments += len(active_appointments)
                        cancelled_appointment_ids.extend(
                            appointment.id for appointment in active_appointments
                        )
                        if (
                            enrolment_was_active
                            and enrolment is not None
                            and enrolment.status != TermEnrolmentStatus.ACTIVE.value
                        ):
                            processed_enrolments += 1
                            expired_enrolment_ids.append(enrolment.id)
            except LifecycleError as exc:
                if exc.code == "STALE_ATTEMPT":
                    skipped += 1
                    continue
                logger.exception(
                    "deadline attempt transition failed",
                    extra={"attempt_id": attempt_item.attempt_id, "code": exc.code},
                )
                skipped += 1
            except Exception:
                logger.exception(
                    "deadline worker attempt processing failed",
                    extra={"attempt_id": attempt_item.attempt_id},
                )
                skipped += 1
        for enrolment_item in plan.enrolments:
            try:
                with self.database.write_session() as session:
                    enrolment = session.get(TermEnrolment, enrolment_item.enrolment_id)
                    if enrolment is None or enrolment.status != TermEnrolmentStatus.ACTIVE.value:
                        skipped += 1
                        continue
                    if additional_opportunity_remaining(session, enrolment, now=current):
                        skipped += 1
                        continue
                    close_at = effective_opportunity_close(session, enrolment, now=current)
                    if close_at is None or close_at < cutover or close_at > current:
                        skipped += 1
                        continue
                    changed = finalize_enrolment_after_deadline(
                        session,
                        enrolment,
                        now=current,
                    )
                    if changed:
                        processed_enrolments += 1
                        expired_enrolment_ids.append(enrolment.id)
            except LifecycleError as exc:
                if exc.code == "STALE_ATTEMPT":
                    skipped += 1
                    continue
                logger.exception(
                    "deadline enrolment transition failed",
                    extra={"enrolment_id": enrolment_item.enrolment_id, "code": exc.code},
                )
                skipped += 1
            except Exception:
                logger.exception(
                    "deadline worker enrolment processing failed",
                    extra={"enrolment_id": enrolment_item.enrolment_id},
                )
                skipped += 1
        return DeadlineRunSummary(
            cutover=cutover,
            processed_attempts=processed_attempts,
            processed_enrolments=processed_enrolments,
            cancelled_appointments=cancelled_appointments,
            skipped=skipped,
            expired_attempt_ids=expired_attempt_ids,
            expired_enrolment_ids=expired_enrolment_ids,
            cancelled_appointment_ids=cancelled_appointment_ids,
        )


class BackfillError(ValueError):
    """Invalid or unsafe backfill request."""


def _validate_backfill_before(before: datetime, cutover: datetime) -> datetime:
    if before.tzinfo is None:
        raise BackfillError("--before must be a UTC timestamp with timezone.")
    offset = before.utcoffset()
    if offset is None:
        raise BackfillError("--before must be a UTC timestamp with timezone.")
    if offset.total_seconds() != 0:
        raise BackfillError("--before must be UTC.")
    value = as_utc(before)
    if value > cutover:
        raise BackfillError("--before must be less than or equal to the deadline cutover.")
    return value


def dry_run_backfill(
    database: Database,
    *,
    before: datetime,
    limit: int = 100,
    call_code: str | None = None,
    term_code: str | None = None,
) -> dict[str, object]:
    """Report matching pre-cutover deadlines without writing anything."""

    if limit < 1 or limit > 1000:
        raise BackfillError("--limit must be between 1 and 1000.")
    with database.read_session() as session:
        cutover = read_deadline_cutover(session)
        if cutover is None:
            raise BackfillError("The deadline cutover setting is missing or invalid.")
        bound = _validate_backfill_before(before, cutover)
        plan = build_deadline_plan(
            session,
            cutover=cutover,
            lower_inclusive=False,
            upper=bound,
            eval_now=bound,
            limit=limit,
            call_code=call_code,
            term_code=term_code,
        )
        attempts, enrolments = _plan_report(session, plan, eval_now=bound)
        return {
            "mode": "dry-run",
            "before": bound.isoformat(),
            "cutover": cutover.isoformat(),
            "limit": limit,
            "filters": {"call_code": call_code, "term_code": term_code},
            "attempts": attempts,
            "enrolments": enrolments,
            "counts": {
                "attempts": len(attempts),
                "enrolments": len(enrolments),
                "appointments": sum(
                    len(item["cancelled_appointment_ids"])
                    for item in attempts
                    if isinstance(item["cancelled_appointment_ids"], list)
                ),
            },
        }


def apply_backfill(
    database: Database,
    *,
    before: datetime,
    limit: int = 100,
    call_code: str | None = None,
    term_code: str | None = None,
    operator: str,
    environment: str,
) -> dict[str, object]:
    """Apply bounded pre-cutover deadlines with notifications suppressed."""

    if limit < 1 or limit > 1000:
        raise BackfillError("--limit must be between 1 and 1000.")
    with database.read_session() as session:
        cutover = read_deadline_cutover(session)
        if cutover is None:
            raise BackfillError("The deadline cutover setting is missing or invalid.")
        bound = _validate_backfill_before(before, cutover)
        plan = build_deadline_plan(
            session,
            cutover=cutover,
            lower_inclusive=False,
            upper=bound,
            eval_now=bound,
            limit=limit,
            call_code=call_code,
            term_code=term_code,
        )
        attempts, enrolments = _plan_report(session, plan, eval_now=bound)
    expired_attempt_ids: list[str] = []
    expired_enrolment_ids: list[str] = []
    cancelled_appointment_ids: list[str] = []
    skipped = 0
    for attempt_item in plan.attempts:
        with database.write_session() as session:
            attempt = session.get(ThesisAttempt, attempt_item.attempt_id)
            if attempt is None or attempt.status not in DUE_ATTEMPT_STATUSES:
                skipped += 1
                continue
            call = session.get(DefenceCall, attempt.call_id)
            if call is None:
                skipped += 1
                continue
            deadline = as_utc(call.submission_deadline)
            if deadline >= cutover or deadline > bound:
                skipped += 1
                continue
            active_appointments = _active_appointments(session, attempt.id)
            enrolment = session.get(TermEnrolment, attempt.term_enrolment_id)
            enrolment_was_active = (
                enrolment is not None and enrolment.status == TermEnrolmentStatus.ACTIVE.value
            )
            changed = expire_attempt(
                session,
                attempt,
                call=call,
                effective_at=deadline,
                now=bound,
                expiry_reason="SUBMISSION_DEADLINE_PASSED",
                appointment_cancel_reason="SUBMISSION_DEADLINE_EXPIRED",
                emit_notifications=False,
                notification_hook=None,
            )
            if changed:
                expired_attempt_ids.append(attempt.id)
                cancelled_appointment_ids.extend(
                    appointment.id for appointment in active_appointments
                )
                if (
                    enrolment_was_active
                    and enrolment is not None
                    and enrolment.status != TermEnrolmentStatus.ACTIVE.value
                ):
                    expired_enrolment_ids.append(enrolment.id)
            else:
                skipped += 1
    for enrolment_item in plan.enrolments:
        with database.write_session() as session:
            enrolment = session.get(TermEnrolment, enrolment_item.enrolment_id)
            if enrolment is None or enrolment.status != TermEnrolmentStatus.ACTIVE.value:
                skipped += 1
                continue
            if additional_opportunity_remaining(session, enrolment, now=bound):
                skipped += 1
                continue
            close_at = effective_opportunity_close(session, enrolment, now=bound)
            if close_at is None or close_at >= cutover or close_at > bound:
                skipped += 1
                continue
            changed = finalize_enrolment_after_deadline(session, enrolment, now=bound)
            if changed:
                expired_enrolment_ids.append(enrolment.id)
            else:
                skipped += 1
    counts = {
        "attempts": len(expired_attempt_ids),
        "enrolments": len(expired_enrolment_ids),
        "appointments": len(cancelled_appointment_ids),
        "skipped": skipped,
    }
    with database.write_session() as session:
        record_audit(
            session,
            action="enrollment.deadline.backfill_applied",
            entity_type="enrollment_deadline_backfill",
            entity_id=None,
            actor_user_id=None,
            after={
                "operator": operator,
                "environment": environment,
                "before": bound.isoformat(),
                "cutover": cutover.isoformat(),
                "limit": limit,
                "filters": {"call_code": call_code, "term_code": term_code},
                "counts": counts,
                "attempt_ids": expired_attempt_ids,
                "enrolment_ids": expired_enrolment_ids,
                "cancelled_appointment_ids": cancelled_appointment_ids,
            },
        )
    return {
        "mode": "apply",
        "operator": operator,
        "environment": environment,
        "before": bound.isoformat(),
        "cutover": cutover.isoformat(),
        "limit": limit,
        "filters": {"call_code": call_code, "term_code": term_code},
        "attempts": attempts,
        "enrolments": enrolments,
        "counts": counts,
        "applied": {
            "attempt_ids": expired_attempt_ids,
            "enrolment_ids": expired_enrolment_ids,
            "cancelled_appointment_ids": cancelled_appointment_ids,
        },
    }


def count_active_appointments(session: Session, attempt_id: str) -> int:
    """Return the count of active appointments for one attempt."""

    return int(
        session.scalar(
            select(func.count())
            .select_from(DefenceAppointment)
            .where(
                DefenceAppointment.attempt_id == attempt_id,
                DefenceAppointment.state.in_(_ACTIVE_APPOINTMENT_STATES),
            )
        )
        or 0
    )


__all__ = [
    "BackfillError",
    "DEADLINE_CUTOVER_KEY",
    "DeadlinePlan",
    "DeadlineRunSummary",
    "DueAttempt",
    "DueEnrolment",
    "EnrollmentDeadlineWorker",
    "apply_backfill",
    "build_deadline_plan",
    "count_active_appointments",
    "dry_run_backfill",
    "read_deadline_cutover",
]
