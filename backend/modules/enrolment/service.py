"""Read services for eligibility decisions, attempts, and term outcomes."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime, time

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.committees.models import Committee
from backend.modules.enrolment import repository
from backend.modules.enrolment.commands import (
    EligibilityCommandError,
    EnrolmentCommandError,
    confirm_enrolment_attempt,
    record_eligibility_decision,
)
from backend.modules.enrolment.lifecycle import (
    LifecycleError,
    close_term_enrolment_for_correction,
)
from backend.modules.enrolment.models import (
    ACTIVE_ATTEMPT_STATUSES,
    EligibilityDecision,
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.enrolment.schemas import (
    EligibilityCandidateRead,
    EligibilityDecisionList,
    EligibilityDecisionRead,
    EligibilityRunRead,
    StudentTermCalendarCallRead,
    StudentTermCalendarRead,
    TermCalendarAction,
    TermEnrolmentAttemptSummary,
    TermEnrolmentList,
    TermEnrolmentRead,
    TermEnrolmentRemove,
    TermEnrolmentReplace,
    ThesisAttemptCancel,
    ThesisAttemptList,
    ThesisAttemptRead,
    ThesisTermOutcomeRead,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.notifications.templates import THESIS_UNINSCRIBED_TEMPLATE
from backend.modules.notifications.workflow import notify
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Student
from backend.modules.reference.models import AcademicYear, DefenceCall, Degree, Term
from backend.modules.registrar import repository as registrar_repository
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask
from backend.modules.registrar.schemas import (
    RegistrarActionCallRead,
    RegistrarActionsRead,
    RegistrarActionTermRead,
    RegistrarEligibilityRecord,
    RegistrarEnrolmentConfirm,
    RegistrarUninscription,
)
from backend.modules.registrar.service import (
    _task_read,
    _thesis_recipients,
    create_inscription_task_in_transaction,
)
from backend.modules.registrar.templates import ELIGIBILITY_TEMPLATE, ENROLMENT_TEMPLATE
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.modules.theses.service import ThesisService
from backend.platform.db import Database
from backend.platform.errors import ErrorCode
from backend.platform.problems import conflict as _conflict
from backend.platform.problems import forbidden as _forbidden
from backend.platform.problems import not_found as _not_found
from backend.platform.problems import problem as _problem
from backend.platform.problems import stale as _stale
from backend.platform.problems import validation as _validation
from backend.shared.domain import (
    DefenceCallKind,
    EligibilityResult,
    EligibilitySource,
    RecordStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.time import utc_now


def _eligibility_read(value: EligibilityDecision) -> EligibilityDecisionRead:
    return EligibilityDecisionRead(
        id=value.id,
        thesis_id=value.thesis_id,
        student_id=value.student_id,
        result=EligibilityResult(value.result),
        source=EligibilitySource(value.source),
        reason_code=value.reason_code,
        reason_text=value.reason_text,
        external_reference=value.external_reference,
        decided_at=value.decided_at,
        notified_at=value.notified_at,
        event_id=value.event_id,
        reconciliation_event_id=value.reconciliation_event_id,
        superseded_by_id=value.superseded_by_id,
        correction_reason=value.correction_reason,
        student_visible=value.student_visible,
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _term_outcome_read(value: ThesisTermOutcome) -> ThesisTermOutcomeRead:
    return ThesisTermOutcomeRead(
        id=value.id,
        thesis_id=value.thesis_id,
        term_id=value.term_id,
        term_enrolment_id=value.term_enrolment_id,
        status=ThesisTermOutcomeStatus(value.status),
        reason=value.reason,
        source_event_id=value.source_event_id,
        source_attempt_id=value.source_attempt_id,
        decided_at=value.decided_at,
        actor_user_id=value.actor_user_id,
        notification_reference=value.notification_reference,
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _attempt_read(
    value: ThesisAttempt,
    outcome: ThesisTermOutcome | None,
) -> ThesisAttemptRead:
    return ThesisAttemptRead(
        id=value.id,
        term_enrolment_id=value.term_enrolment_id,
        thesis_id=value.thesis_id,
        student_id=value.student_id,
        term_id=value.term_id,
        call_id=value.call_id,
        status=ThesisAttemptStatus(value.status),
        academic_record_reference=value.academic_record_reference,
        enrolment_source=ThesisAttemptEnrolmentSource(value.enrolment_source),
        enrolment_confirmed_at=value.enrolment_confirmed_at,
        registrar_event_id=value.registrar_event_id,
        late_reason=value.late_reason,
        late_confirmation_reference=value.late_confirmation_reference,
        additional_call_eligible_at=value.additional_call_eligible_at,
        cancellation_reason=value.cancellation_reason,
        submitted_at=value.submitted_at,
        approved_at=value.approved_at,
        expired_at=value.expired_at,
        expiry_reason=value.expiry_reason,
        defended_at=value.defended_at,
        closed_at=value.closed_at,
        close_reason=value.close_reason,
        cancelled_at=value.cancelled_at,
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
        term_outcome=_term_outcome_read(outcome) if outcome is not None else None,
    )


def _term_enrolment_read(
    value: TermEnrolment,
    *,
    attempts: list[ThesisAttempt],
    calls: dict[str, DefenceCall],
    outcome: ThesisTermOutcome | None,
) -> TermEnrolmentRead:
    summaries: list[TermEnrolmentAttemptSummary] = []
    for attempt in attempts:
        call = calls.get(attempt.call_id)
        if call is None:
            continue
        summaries.append(
            TermEnrolmentAttemptSummary(
                id=attempt.id,
                call_id=attempt.call_id,
                call_code=call.code,
                call_name=call.name,
                call_kind=DefenceCallKind(call.kind),
                status=ThesisAttemptStatus(attempt.status),
                enrolment_source=ThesisAttemptEnrolmentSource(attempt.enrolment_source),
                enrolment_confirmed_at=attempt.enrolment_confirmed_at,
                additional_call_eligible_at=attempt.additional_call_eligible_at,
                cancellation_reason=attempt.cancellation_reason,
                submitted_at=attempt.submitted_at,
                approved_at=attempt.approved_at,
                expired_at=attempt.expired_at,
                expiry_reason=attempt.expiry_reason,
                defended_at=attempt.defended_at,
                closed_at=attempt.closed_at,
                close_reason=attempt.close_reason,
                cancelled_at=attempt.cancelled_at,
                version=attempt.version,
            )
        )
    return TermEnrolmentRead(
        id=value.id,
        student_id=value.student_id,
        thesis_id=value.thesis_id,
        term_id=value.term_id,
        status=TermEnrolmentStatus(value.status),
        terminal_at=value.terminal_at,
        terminal_reason=value.terminal_reason,
        replaced_from_enrolment_id=value.replaced_from_enrolment_id,
        replaced_by_enrolment_id=value.replaced_by_enrolment_id,
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
        attempts=summaries,
        outcome=(
            _term_outcome_read(outcome)
            if outcome is not None and outcome.term_enrolment_id == value.id
            else None
        ),
    )


def _select_calendar_term(terms: list[Term], now: datetime) -> Term | None:
    open_terms = [
        term for term in terms if term.enrolment_opens_at <= now <= term.enrolment_closes_at
    ]
    if open_terms:
        return min(open_terms, key=lambda term: (term.enrolment_closes_at, term.id))
    upcoming = [term for term in terms if term.enrolment_opens_at > now]
    if upcoming:
        return min(upcoming, key=lambda term: (term.enrolment_opens_at, term.id))
    return terms[0] if terms else None


def _select_calendar_call(
    calls: list[DefenceCall],
    now: datetime,
) -> DefenceCall | None:
    open_calls = [
        call for call in calls if call.enrolment_opens_at <= now <= call.enrolment_closes_at
    ]
    if open_calls:
        return min(open_calls, key=lambda call: (call.enrolment_closes_at, call.id))
    upcoming = [call for call in calls if call.enrolment_opens_at > now]
    if upcoming:
        return min(upcoming, key=lambda call: (call.enrolment_opens_at, call.id))
    if not calls:
        return None
    return max(calls, key=lambda call: (call.enrolment_closes_at, call.id))


def _calendar_action(
    *,
    now: datetime,
    term: Term,
    current_call: DefenceCall | None,
    attempt: ThesisAttempt | None,
    decision: EligibilityDecision | None,
) -> TermCalendarAction:
    if attempt is not None:
        return TermCalendarAction.ENROLLED
    if decision is None and now > term.inscription_deadline:
        return TermCalendarAction.CONTACT_REGISTRAR
    if current_call is None:
        return TermCalendarAction.TO_BE_CONFIRMED
    if decision is not None and decision.result != EligibilityResult.ELIGIBLE.value:
        return TermCalendarAction.CONTACT_REGISTRAR
    if current_call.enrolment_opens_at <= now <= current_call.enrolment_closes_at:
        if decision is not None:
            return TermCalendarAction.ENROL
        return TermCalendarAction.WAIT_FOR_ELIGIBILITY
    if now < current_call.enrolment_opens_at:
        return TermCalendarAction.WAIT_FOR_WINDOW
    return TermCalendarAction.CONTACT_REGISTRAR


def _eligibility_candidates(
    session: Session,
    term: Term,
) -> list[EligibilityCandidateRead]:
    """Return inscribed theses that still need an official eligibility result."""

    theses = list(
        session.scalars(select(Thesis).where(Thesis.status == ThesisStatus.INSCRIBED.value)).all()
    )
    confirmations = registrar_repository.latest_confirmations_for_theses(
        session,
        [thesis.id for thesis in theses],
    )
    candidates: list[EligibilityCandidateRead] = []
    for thesis in theses:
        student = session.get(Student, thesis.student_id)
        if student is None or student.status != RecordStatus.ACTIVE.value:
            continue
        degree_rows = [
            row
            for row in session.scalars(
                select(ThesisDegree)
                .where(ThesisDegree.thesis_id == thesis.id)
                .order_by(ThesisDegree.kind, ThesisDegree.code)
            ).all()
            if row.kind == ThesisDegreeKind.PRIMARY.value
        ]
        degree_ids = {row.degree_id for row in degree_rows}
        if not degree_ids:
            continue
        active_degrees = set(
            session.scalars(
                select(Degree.id).where(
                    Degree.id.in_(degree_ids),
                    Degree.status == RecordStatus.ACTIVE.value,
                )
            ).all()
        )
        if active_degrees != degree_ids:
            continue
        confirmation = confirmations.get(thesis.id)
        effective_at = (
            confirmation.applied_at or confirmation.created_at
            if confirmation is not None
            else thesis.updated_at
        )
        if effective_at > term.inscription_deadline:
            continue
        active_attempt = session.scalar(
            select(ThesisAttempt.id)
            .where(
                ThesisAttempt.thesis_id == thesis.id,
                ThesisAttempt.term_id == term.id,
                ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
            )
            .limit(1)
        )
        if active_attempt is not None:
            continue
        current_decision = session.scalar(
            select(EligibilityDecision.id)
            .where(
                EligibilityDecision.thesis_id == thesis.id,
                EligibilityDecision.superseded_by_id.is_(None),
            )
            .limit(1)
        )
        if current_decision is not None:
            continue
        candidates.append(
            EligibilityCandidateRead(
                thesis_id=thesis.id,
                student_id=student.id,
                student_registrar_user_id=student.registrar_user_id,
                student_name=student.person.display_name,
                student_short_name=student.person.short_name,
                degree_codes=[row.code for row in degree_rows],
                title=thesis.title,
                effective_inscription_at=effective_at,
            )
        )
    candidates.sort(key=lambda candidate: (candidate.student_name, candidate.title))
    return candidates


class EnrolmentService:
    """Read eligibility, attempts, and term outcomes with object-level access."""

    def __init__(self, database: Database, settings: Settings) -> None:
        self.database = database
        self.settings = settings
        self.theses = ThesisService(database, timezone=settings.timezone)

    def _require(self, actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _forbidden()

    def run_candidates(
        self,
        actor: Actor,
        *,
        term_id: str,
        context: RequestContext,
    ) -> EligibilityRunRead:
        self._require(actor, Permission.ELIGIBILITY_RUN)
        with self.database.write_session() as session:
            term = repository.get_term(session, term_id)
            if term is None:
                raise _not_found("The term does not exist.")
            if term.status != RecordStatus.ACTIVE.value:
                raise _not_found("The term is not active.")
            candidates = _eligibility_candidates(session, term)
            record_audit(
                session,
                action="eligibility.run.computed",
                entity_type="term",
                entity_id=term.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"candidate_count": len(candidates)},
            )
            return EligibilityRunRead(
                term_id=term.id,
                term_code=term.code,
                term_name=term.name,
                generated_at=utc_now(),
                candidate_count=len(candidates),
                candidates=candidates,
            )

    def list_eligibility(
        self,
        actor: Actor,
        *,
        limit: int,
        offset: int,
    ) -> EligibilityDecisionList:
        self._require(actor, Permission.ELIGIBILITY_READ)
        with self.database.read_session() as session:
            rows, total = repository.list_eligibility_decisions(
                session,
                limit=limit,
                offset=offset,
            )
            return EligibilityDecisionList(
                items=[_eligibility_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def list_attempts(
        self,
        actor: Actor,
        *,
        thesis_id: str,
        limit: int,
        offset: int,
    ) -> ThesisAttemptList:
        self._require(actor, Permission.ENROLMENT_READ)
        self.theses.get_thesis(actor, thesis_id)
        with self.database.read_session() as session:
            rows, total = repository.list_attempts_for_thesis(
                session,
                thesis_id=thesis_id,
                limit=limit,
                offset=offset,
            )
            outcomes = repository.outcomes_for_scope(session, thesis_ids=[thesis_id])
            items = [_attempt_read(row, outcomes.get((row.thesis_id, row.term_id))) for row in rows]
            return ThesisAttemptList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_attempt(self, actor: Actor, attempt_id: str) -> ThesisAttemptRead:
        self._require(actor, Permission.ENROLMENT_READ)
        with self.database.read_session() as session:
            attempt = repository.get_attempt(session, attempt_id)
            if attempt is None:
                raise _not_found("The thesis attempt does not exist.")
            self.theses.get_thesis(actor, attempt.thesis_id)
            outcome = repository.get_term_outcome(
                session,
                thesis_id=attempt.thesis_id,
                term_id=attempt.term_id,
            )
            return _attempt_read(attempt, outcome)

    def _load_enrolment_read(
        self,
        session: Session,
        enrolment: TermEnrolment,
        *,
        attempts: list[ThesisAttempt] | None = None,
    ) -> TermEnrolmentRead:
        rows = (
            attempts
            if attempts is not None
            else repository.attempts_for_term_enrolments(session, [enrolment.id])
        )
        calls = repository.calls_by_ids(session, [row.call_id for row in rows])
        outcome = repository.get_term_outcome(
            session,
            thesis_id=enrolment.thesis_id,
            term_id=enrolment.term_id,
        )
        return _term_enrolment_read(
            enrolment,
            attempts=rows,
            calls=calls,
            outcome=outcome,
        )

    def list_term_enrolments(
        self,
        actor: Actor,
        *,
        thesis_id: str,
        limit: int,
        offset: int,
    ) -> TermEnrolmentList:
        self._require(actor, Permission.TERM_ENROLMENT_READ)
        self.theses.get_thesis(actor, thesis_id)
        with self.database.read_session() as session:
            rows, total = repository.list_term_enrolments_for_thesis(
                session,
                thesis_id=thesis_id,
                limit=limit,
                offset=offset,
            )
            enrolment_ids = [row.id for row in rows]
            attempts_by_enrolment: dict[str, list[ThesisAttempt]] = {}
            all_attempts = repository.attempts_for_term_enrolments(session, enrolment_ids)
            for attempt in all_attempts:
                attempts_by_enrolment.setdefault(attempt.term_enrolment_id, []).append(attempt)
            calls = repository.calls_by_ids(
                session,
                [row.call_id for row in all_attempts],
            )
            outcomes = repository.outcomes_for_scope(session, thesis_ids=[thesis_id])
            items = [
                _term_enrolment_read(
                    row,
                    attempts=attempts_by_enrolment.get(row.id, []),
                    calls=calls,
                    outcome=outcomes.get((row.thesis_id, row.term_id)),
                )
                for row in rows
            ]
            return TermEnrolmentList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_term_enrolment(
        self,
        actor: Actor,
        term_enrolment_id: str,
    ) -> TermEnrolmentRead:
        self._require(actor, Permission.TERM_ENROLMENT_READ)
        with self.database.read_session() as session:
            enrolment = repository.get_term_enrolment(session, term_enrolment_id)
            if enrolment is None:
                raise _not_found("The term enrolment does not exist.")
            self.theses.get_thesis(actor, enrolment.thesis_id)
            return self._load_enrolment_read(session, enrolment)

    def _validate_correction_target(
        self,
        enrolment: TermEnrolment,
        *,
        version: int,
        reason: str,
        session: Session,
    ) -> str:
        clean_reason = reason.strip()
        if not clean_reason:
            raise _validation("reason", "A correction reason is required.")
        if enrolment.version != version:
            raise _stale()
        if enrolment.status != TermEnrolmentStatus.ACTIVE.value:
            raise _problem(
                409,
                ErrorCode.TERM_ENROLMENT_CORRECTION_BLOCKED,
                "Only an active term enrolment can be corrected.",
            )
        committee = session.scalar(
            select(Committee.id)
            .join(ThesisAttempt, ThesisAttempt.id == Committee.attempt_id)
            .where(ThesisAttempt.term_enrolment_id == enrolment.id)
            .limit(1)
        )
        appointment = session.scalar(
            select(DefenceAppointment.id)
            .join(ThesisAttempt, ThesisAttempt.id == DefenceAppointment.attempt_id)
            .where(ThesisAttempt.term_enrolment_id == enrolment.id)
            .limit(1)
        )
        if committee is not None or appointment is not None:
            raise _problem(
                409,
                ErrorCode.TERM_ENROLMENT_CORRECTION_BLOCKED,
                "The term enrolment has a committee or defence appointment and cannot "
                "be corrected.",
            )
        return clean_reason

    def remove_term_enrolment(
        self,
        actor: Actor,
        term_enrolment_id: str,
        payload: TermEnrolmentRemove,
        context: RequestContext,
    ) -> TermEnrolmentRead:
        self._require(actor, Permission.TERM_ENROLMENT_CORRECTION)
        try:
            return self._remove_term_enrolment(actor, term_enrolment_id, payload, context)
        except StaleDataError as exc:
            raise _stale() from exc
        except LifecycleError as exc:
            if exc.code == "STALE_ATTEMPT":
                raise _stale() from exc
            raise

    def _remove_term_enrolment(
        self,
        actor: Actor,
        term_enrolment_id: str,
        payload: TermEnrolmentRemove,
        context: RequestContext,
    ) -> TermEnrolmentRead:
        with self.database.write_session() as session:
            enrolment = repository.get_term_enrolment(session, term_enrolment_id)
            if enrolment is None:
                raise _not_found("The term enrolment does not exist.")
            self.theses.get_thesis(actor, enrolment.thesis_id)
            reason = self._validate_correction_target(
                enrolment,
                version=payload.version,
                reason=payload.reason,
                session=session,
            )
            now = utc_now()
            before = {
                "status": enrolment.status,
                "terminal_at": enrolment.terminal_at,
                "terminal_reason": enrolment.terminal_reason,
                "replaced_from_enrolment_id": enrolment.replaced_from_enrolment_id,
                "replaced_by_enrolment_id": enrolment.replaced_by_enrolment_id,
                "version": enrolment.version,
            }
            cancelled_ids = close_term_enrolment_for_correction(
                session,
                enrolment,
                now=now,
                reason=reason,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
            )
            record_audit(
                session,
                action="term_enrolment.removed",
                entity_type="term_enrolment",
                entity_id=enrolment.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                reason=reason,
                before=before,
                after={
                    "status": enrolment.status,
                    "terminal_at": enrolment.terminal_at,
                    "terminal_reason": enrolment.terminal_reason,
                    "replaced_from_enrolment_id": enrolment.replaced_from_enrolment_id,
                    "replaced_by_enrolment_id": enrolment.replaced_by_enrolment_id,
                    "cancelled_attempt_ids": cancelled_ids,
                },
            )
            return self._load_enrolment_read(session, enrolment)

    def replace_term_enrolment(
        self,
        actor: Actor,
        term_enrolment_id: str,
        payload: TermEnrolmentReplace,
        context: RequestContext,
    ) -> TermEnrolmentRead:
        self._require(actor, Permission.TERM_ENROLMENT_CORRECTION)
        try:
            return self._replace_term_enrolment(actor, term_enrolment_id, payload, context)
        except StaleDataError as exc:
            raise _stale() from exc
        except LifecycleError as exc:
            if exc.code == "STALE_ATTEMPT":
                raise _stale() from exc
            raise

    def _replace_term_enrolment(
        self,
        actor: Actor,
        term_enrolment_id: str,
        payload: TermEnrolmentReplace,
        context: RequestContext,
    ) -> TermEnrolmentRead:
        with self.database.write_session() as session:
            enrolment = repository.get_term_enrolment(session, term_enrolment_id)
            if enrolment is None:
                raise _not_found("The term enrolment does not exist.")
            self.theses.get_thesis(actor, enrolment.thesis_id)
            reason = self._validate_correction_target(
                enrolment,
                version=payload.version,
                reason=payload.reason,
                session=session,
            )
            replacement_student = session.get(Student, payload.student_id)
            if replacement_student is None:
                raise _validation("student_id", "The student does not exist.")
            replacement_thesis = session.get(Thesis, payload.thesis_id)
            if replacement_thesis is None:
                raise _validation("thesis_id", "The thesis does not exist.")
            replacement_term = session.get(Term, payload.term_id)
            if replacement_term is None:
                raise _validation("term_id", "The term does not exist.")
            if replacement_thesis.student_id != replacement_student.id:
                raise _validation(
                    "thesis_id",
                    "The thesis does not belong to the replacement student.",
                )
            if replacement_thesis.status != ThesisStatus.INSCRIBED.value:
                raise _conflict("The replacement thesis is not inscribed.")
            now = utc_now()
            before = {
                "status": enrolment.status,
                "terminal_at": enrolment.terminal_at,
                "terminal_reason": enrolment.terminal_reason,
                "student_id": enrolment.student_id,
                "thesis_id": enrolment.thesis_id,
                "term_id": enrolment.term_id,
                "replaced_from_enrolment_id": enrolment.replaced_from_enrolment_id,
                "replaced_by_enrolment_id": enrolment.replaced_by_enrolment_id,
                "version": enrolment.version,
            }
            cancelled_ids = close_term_enrolment_for_correction(
                session,
                enrolment,
                now=now,
                reason=reason,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
            )
            other_active = session.scalar(
                select(TermEnrolment.id)
                .where(
                    TermEnrolment.student_id == replacement_student.id,
                    TermEnrolment.status == TermEnrolmentStatus.ACTIVE.value,
                    TermEnrolment.id != enrolment.id,
                )
                .limit(1)
            )
            active_attempt = session.scalar(
                select(ThesisAttempt.id)
                .where(
                    ThesisAttempt.thesis_id == replacement_thesis.id,
                    ThesisAttempt.term_id == replacement_term.id,
                    ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
                )
                .limit(1)
            )
            if other_active is not None or active_attempt is not None:
                raise _problem(
                    409,
                    ErrorCode.TERM_ENROLMENT_REPLACEMENT_CONFLICT,
                    "The replacement scope conflicts with an active term enrolment or attempt.",
                )
            replacement = TermEnrolment(
                student_id=replacement_student.id,
                thesis_id=replacement_thesis.id,
                term_id=replacement_term.id,
                status=TermEnrolmentStatus.ACTIVE.value,
                replaced_from_enrolment_id=enrolment.id,
            )
            session.add(replacement)
            try:
                session.flush()
            except IntegrityError as exc:
                message = str(exc.orig).lower()
                if (
                    "uq_term_enrolment_active_student" in message
                    or "term_enrolment.student_id" in message
                    or "uq_term_enrolment_replaced_from" in message
                    or "term_enrolment.replaced_from_enrolment_id" in message
                    or "term_enrolment_i" in message
                ):
                    raise _problem(
                        409,
                        ErrorCode.TERM_ENROLMENT_REPLACEMENT_CONFLICT,
                        "The replacement scope conflicts with another term enrolment.",
                    ) from exc
                raise
            enrolment.replaced_by_enrolment_id = replacement.id
            session.flush()
            record_audit(
                session,
                action="term_enrolment.replaced",
                entity_type="term_enrolment",
                entity_id=enrolment.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                reason=reason,
                before=before,
                after={
                    "status": enrolment.status,
                    "terminal_at": enrolment.terminal_at,
                    "terminal_reason": enrolment.terminal_reason,
                    "replaced_by_enrolment_id": enrolment.replaced_by_enrolment_id,
                    "replacement_enrolment_id": replacement.id,
                    "replacement_student_id": replacement.student_id,
                    "replacement_thesis_id": replacement.thesis_id,
                    "replacement_term_id": replacement.term_id,
                    "cancelled_attempt_ids": cancelled_ids,
                },
            )
            return self._load_enrolment_read(session, replacement, attempts=[])

    def get_registrar_actions(
        self,
        actor: Actor,
        *,
        thesis_id: str,
    ) -> RegistrarActionsRead:
        self._require(actor, Permission.REGISTRAR_TASK_READ)
        self.theses.get_thesis(actor, thesis_id)
        with self.database.read_session() as session:
            thesis = session.get(Thesis, thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            student = session.get(Student, thesis.student_id)
            if student is None:
                raise _not_found("The student does not exist.")
            degree_rows = list(
                session.scalars(
                    select(ThesisDegree)
                    .where(
                        ThesisDegree.thesis_id == thesis.id,
                        ThesisDegree.kind == ThesisDegreeKind.PRIMARY.value,
                    )
                    .order_by(ThesisDegree.code)
                ).all()
            )
            terms = list(
                session.scalars(
                    select(Term)
                    .join(AcademicYear, AcademicYear.id == Term.academic_year_id)
                    .where(
                        Term.status == RecordStatus.ACTIVE.value,
                        AcademicYear.status == RecordStatus.ACTIVE.value,
                    )
                    .order_by(Term.starts_on.desc(), Term.id)
                    .limit(20)
                ).all()
            )
            term_ids = [term.id for term in terms]
            calls = (
                list(
                    session.scalars(
                        select(DefenceCall)
                        .where(
                            DefenceCall.term_id.in_(term_ids),
                            DefenceCall.status == RecordStatus.ACTIVE.value,
                        )
                        .order_by(DefenceCall.enrolment_opens_at, DefenceCall.id)
                    ).all()
                )
                if term_ids
                else []
            )
            years = (
                {
                    year.id: year
                    for year in session.scalars(
                        select(AcademicYear).where(
                            AcademicYear.id.in_({term.academic_year_id for term in terms})
                        )
                    ).all()
                }
                if terms
                else {}
            )
            decisions = list(
                session.scalars(
                    select(EligibilityDecision)
                    .where(EligibilityDecision.thesis_id == thesis.id)
                    .order_by(
                        EligibilityDecision.decided_at.desc(),
                        EligibilityDecision.created_at.desc(),
                        EligibilityDecision.id.desc(),
                    )
                ).all()
            )
            attempt_rows = list(
                session.scalars(
                    select(ThesisAttempt)
                    .where(ThesisAttempt.thesis_id == thesis.id)
                    .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id)
                ).all()
            )
            outcomes = repository.outcomes_for_scope(session, thesis_ids=[thesis.id])
            attempts = [
                _attempt_read(
                    attempt,
                    outcomes.get((attempt.thesis_id, attempt.term_id)),
                )
                for attempt in attempt_rows
            ]
            inscription_task = session.scalar(
                select(RegistrarTask)
                .where(
                    RegistrarTask.thesis_id == thesis.id,
                    RegistrarTask.task_type == RegistrarTaskType.THESIS_INSCRIPTION.value,
                    RegistrarTask.status == RegistrarTaskStatus.PENDING.value,
                )
                .order_by(RegistrarTask.created_at.desc(), RegistrarTask.id.desc())
                .limit(1)
            )
            committee_exists = (
                session.scalar(
                    select(Committee.id)
                    .join(ThesisAttempt, ThesisAttempt.id == Committee.attempt_id)
                    .where(ThesisAttempt.thesis_id == thesis.id)
                    .limit(1)
                )
                is not None
            )
            appointment_exists = (
                session.scalar(
                    select(DefenceAppointment.id)
                    .join(ThesisAttempt, ThesisAttempt.id == DefenceAppointment.attempt_id)
                    .where(ThesisAttempt.thesis_id == thesis.id)
                    .limit(1)
                )
                is not None
            )
            can_correct_inscription = Permission.INSCRIPTION_CORRECTION in actor.permissions
            can_uninscribe = (
                can_correct_inscription
                and thesis.status == ThesisStatus.INSCRIBED.value
                and not decisions
                and not attempt_rows
                and not committee_exists
                and not appointment_exists
            )
            return RegistrarActionsRead(
                thesis_id=thesis.id,
                thesis_status=ThesisStatus(thesis.status),
                thesis_version=thesis.version,
                student_id=student.id,
                student_registrar_user_id=student.registrar_user_id,
                degree_codes=[row.code for row in degree_rows],
                terms=[
                    RegistrarActionTermRead(
                        id=term.id,
                        code=term.code,
                        name=term.name,
                        academic_year_id=term.academic_year_id,
                        academic_year_code=(
                            years[term.academic_year_id].code
                            if term.academic_year_id in years
                            else ""
                        ),
                    )
                    for term in terms
                ],
                calls=[
                    RegistrarActionCallRead(
                        id=call.id,
                        term_id=call.term_id,
                        code=call.code,
                        name=call.name,
                        kind=DefenceCallKind(call.kind),
                        enrolment_opens_at=call.enrolment_opens_at,
                        enrolment_closes_at=call.enrolment_closes_at,
                    )
                    for call in calls
                ],
                eligibility=[_eligibility_read(decision) for decision in decisions],
                attempts=attempts,
                inscription_task=(
                    _task_read(session, inscription_task) if inscription_task is not None else None
                ),
                can_record_eligibility=Permission.ELIGIBILITY_RECORD in actor.permissions,
                can_correct_eligibility=(Permission.ELIGIBILITY_CORRECTION in actor.permissions),
                can_uninscribe=can_uninscribe,
                can_confirm_enrolment=Permission.ENROLMENT_CONFIRM in actor.permissions,
                can_grant_eligibility=Permission.ENROLMENT_CORRECTION in actor.permissions,
                can_cancel_enrolment=Permission.ENROLMENT_CANCEL in actor.permissions,
                can_complete_inscription=(Permission.REGISTRAR_TASK_COMPLETE in actor.permissions),
            )

    def record_eligibility(
        self,
        actor: Actor,
        *,
        thesis_id: str,
        payload: RegistrarEligibilityRecord,
        context: RequestContext,
    ) -> EligibilityDecisionRead:
        self._require(actor, Permission.ELIGIBILITY_RECORD)
        self.theses.get_thesis(actor, thesis_id)
        with self.database.write_session() as session:
            thesis = session.get(Thesis, thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            if thesis.status != ThesisStatus.INSCRIBED.value:
                raise _conflict("The thesis is not inscribed.")
            student = session.get(Student, thesis.student_id)
            if student is None:
                raise _not_found("The student does not exist.")
            if payload.supersedes_decision_id is not None and (
                Permission.ELIGIBILITY_CORRECTION not in actor.permissions
            ):
                raise _forbidden("This account cannot correct an eligibility decision.")
            try:
                _event, decision = record_eligibility_decision(
                    session,
                    actor,
                    context,
                    thesis=thesis,
                    student=student,
                    year=None,
                    result=payload.result,
                    reason_code=payload.reason_code,
                    reason_text=payload.reason_text,
                    external_reference=payload.external_reference,
                    decided_at=datetime.combine(
                        payload.decided_on,
                        time.min,
                        tzinfo=UTC,
                    ),
                    supersedes_decision_id=payload.supersedes_decision_id,
                    correction_reason=payload.correction_reason,
                    notes=payload.notes,
                )
            except EligibilityCommandError as exc:
                self._raise_command_error(exc)
            return _eligibility_read(decision)

    def uninscribe_thesis(
        self,
        actor: Actor,
        *,
        thesis_id: str,
        payload: RegistrarUninscription,
        context: RequestContext,
    ) -> RegistrarActionsRead:
        self._require(actor, Permission.INSCRIPTION_CORRECTION)
        self.theses.get_thesis(actor, thesis_id)
        with self.database.write_session() as session:
            thesis = session.get(Thesis, thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            if thesis.version != payload.version:
                raise _stale()
            if thesis.status != ThesisStatus.INSCRIBED.value:
                raise _conflict("The thesis is not inscribed.")
            decision = session.scalar(
                select(EligibilityDecision.id)
                .where(EligibilityDecision.thesis_id == thesis.id)
                .limit(1)
            )
            attempt = session.scalar(
                select(ThesisAttempt.id).where(ThesisAttempt.thesis_id == thesis.id).limit(1)
            )
            committee = session.scalar(
                select(Committee.id)
                .join(ThesisAttempt, ThesisAttempt.id == Committee.attempt_id)
                .where(ThesisAttempt.thesis_id == thesis.id)
                .limit(1)
            )
            appointment = session.scalar(
                select(DefenceAppointment.id)
                .join(ThesisAttempt, ThesisAttempt.id == DefenceAppointment.attempt_id)
                .where(ThesisAttempt.thesis_id == thesis.id)
                .limit(1)
            )
            if (
                decision is not None
                or attempt is not None
                or committee is not None
                or appointment is not None
            ):
                raise _conflict(
                    "The inscription correction window is closed because a dependent record exists."
                )

            reason = payload.reason.strip()
            event = RegistrarEvent(
                task_id=None,
                thesis_id=thesis.id,
                student_id=thesis.student_id,
                event_type=RegistrarEventType.THESIS_INSCRIPTION_CORRECTED.value,
                status=RegistrarEventStatus.APPLIED.value,
                external_reference=(
                    (payload.external_reference or "").strip()
                    or f"uninscription:{thesis.id}:{thesis.version}"
                ),
                notes=(payload.notes or "").strip() or reason,
                dedupe_key=f"uninscription:{thesis.id}:{thesis.version}",
                created_by_user_id=actor.user_id,
                applied_at=utc_now(),
            )
            session.add(event)
            session.flush()
            previous_status = thesis.status
            thesis.status = ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value
            create_inscription_task_in_transaction(
                session,
                thesis,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                dedupe_key=f"thesis-inscription:{thesis.id}:correction:{event.id}",
            )
            record_audit(
                session,
                action="thesis.inscription.corrected",
                entity_type="thesis",
                entity_id=thesis.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before={"status": previous_status},
                after={
                    "status": thesis.status,
                    "reason": reason,
                    "event_id": event.id,
                },
            )
            for recipient in _thesis_recipients(session, thesis):
                notify(
                    session,
                    recipient=recipient,
                    template=THESIS_UNINSCRIBED_TEMPLATE,
                    variables={"title": thesis.title, "reason": reason},
                    dedupe_key=f"uninscription:{event.id}:{recipient.person_id}",
                    aggregate_type="registrar_event",
                    aggregate_id=event.id,
                    request_id=context.request_id,
                    exclude_person_id=actor.user.person_id,
                )
        return self.get_registrar_actions(actor, thesis_id=thesis_id)

    def confirm_enrolment(
        self,
        actor: Actor,
        *,
        thesis_id: str,
        payload: RegistrarEnrolmentConfirm,
        context: RequestContext,
    ) -> ThesisAttemptRead:
        self._require(actor, Permission.ENROLMENT_CONFIRM)
        self.theses.get_thesis(actor, thesis_id)
        try:
            with self.database.write_session() as session:
                thesis = session.get(Thesis, thesis_id)
                if thesis is None:
                    raise _not_found("The thesis does not exist.")
                if thesis.status != ThesisStatus.INSCRIBED.value:
                    raise _conflict("The thesis is not inscribed.")
                student = session.get(Student, thesis.student_id)
                if student is None:
                    raise _not_found("The student does not exist.")
                term = session.get(Term, payload.term_id)
                if term is None:
                    raise _not_found("The term does not exist.")
                if term.status != RecordStatus.ACTIVE.value:
                    raise _conflict("The term is not active.")
                year = session.get(AcademicYear, term.academic_year_id)
                if year is None or year.status != RecordStatus.ACTIVE.value:
                    raise _conflict("The academic year is not active.")
                call = session.get(DefenceCall, payload.call_id)
                if call is None or call.term_id != term.id:
                    raise _not_found("The call does not exist for this term.")
                if call.status != RecordStatus.ACTIVE.value:
                    raise _conflict("The call is not active.")
                try:
                    _event, attempt, _reactivating = confirm_enrolment_attempt(
                        session,
                        actor,
                        context,
                        thesis=thesis,
                        student=student,
                        year=year,
                        term=term,
                        call=call,
                        source=payload.enrolment_source,
                        external_reference=payload.external_reference,
                        enrolled_at=datetime.combine(
                            payload.enrolled_on,
                            time.min,
                            tzinfo=UTC,
                        ),
                        late_reason=payload.late_reason,
                        correction_reason=payload.correction_reason,
                        grant_eligibility=payload.grant_eligibility,
                        expected_attempt_id=payload.expected_attempt_id,
                        notes=payload.notes,
                    )
                except EnrolmentCommandError as exc:
                    self._raise_command_error(exc)
                outcome = repository.get_term_outcome(
                    session,
                    thesis_id=attempt.thesis_id,
                    term_id=attempt.term_id,
                )
                return _attempt_read(attempt, outcome)
        except IntegrityError as exc:
            message = str(exc.orig).lower()
            if (
                "uq_term_enrolment_active_student" in message
                or "term_enrolment.student_id" in message
            ):
                raise _problem(
                    409,
                    ErrorCode.ACTIVE_TERM_ENROLMENT_EXISTS,
                    "The student already has an active term enrolment.",
                ) from exc
            if "term_enrolment_id" in message and "not null" in message:
                raise _conflict(
                    "The enrolment attempt could not be linked to a term enrolment."
                ) from exc
            raise

    def export_eligibility_candidates(
        self,
        actor: Actor,
        *,
        term_id: str,
    ) -> tuple[str, bytes]:
        self._require(actor, Permission.ELIGIBILITY_RECORD)
        with self.database.read_session() as session:
            term = repository.get_term(session, term_id)
            if term is None:
                raise _not_found("The term does not exist.")
            if term.status != RecordStatus.ACTIVE.value:
                raise _conflict("The term is not active.")
            year = session.get(AcademicYear, term.academic_year_id)
            if year is None:
                raise _not_found("The academic year does not exist.")
            candidates = _eligibility_candidates(session, term)
            buffer = io.StringIO()
            writer = csv.writer(buffer, lineterminator="\n")
            writer.writerow(ELIGIBILITY_TEMPLATE.columns)
            for candidate in candidates:
                thesis = session.get(Thesis, candidate.thesis_id)
                writer.writerow(
                    [
                        ELIGIBILITY_TEMPLATE.id,
                        "",
                        year.code,
                        candidate.student_registrar_user_id or "",
                        thesis.registrar_reference if thesis is not None else "",
                        "",
                        "",
                        "",
                        "",
                        "",
                    ]
                )
        return f"tfemngr-eligibility-candidates-{term.code}.csv", buffer.getvalue().encode("utf-8")

    def export_enrolment_candidates(
        self,
        actor: Actor,
        *,
        term_id: str,
        call_id: str,
    ) -> tuple[str, bytes]:
        self._require(actor, Permission.ENROLMENT_CONFIRM)
        with self.database.read_session() as session:
            term = repository.get_term(session, term_id)
            if term is None:
                raise _not_found("The term does not exist.")
            if term.status != RecordStatus.ACTIVE.value:
                raise _conflict("The term is not active.")
            year = session.get(AcademicYear, term.academic_year_id)
            if year is None:
                raise _not_found("The academic year does not exist.")
            call = session.get(DefenceCall, call_id)
            if call is None or call.term_id != term.id:
                raise _not_found("The call does not exist for this term.")
            if call.status != RecordStatus.ACTIVE.value:
                raise _conflict("The call is not active.")
            source = (
                ThesisAttemptEnrolmentSource.ADDITIONAL.value
                if call.kind == DefenceCallKind.ADDITIONAL.value
                else ThesisAttemptEnrolmentSource.ORDINARY.value
            )
            decisions = list(
                session.scalars(
                    select(EligibilityDecision)
                    .join(Thesis, Thesis.id == EligibilityDecision.thesis_id)
                    .where(
                        EligibilityDecision.superseded_by_id.is_(None),
                        EligibilityDecision.result == EligibilityResult.ELIGIBLE.value,
                        Thesis.status == ThesisStatus.INSCRIBED.value,
                    )
                    .order_by(EligibilityDecision.student_id)
                ).all()
            )
            buffer = io.StringIO()
            writer = csv.writer(buffer, lineterminator="\n")
            writer.writerow(ENROLMENT_TEMPLATE.columns)
            for decision in decisions:
                existing = session.scalar(
                    select(ThesisAttempt.id)
                    .where(
                        ThesisAttempt.thesis_id == decision.thesis_id,
                        ThesisAttempt.term_id == term.id,
                        ThesisAttempt.call_id == call.id,
                    )
                    .limit(1)
                )
                if existing is not None:
                    continue
                active = session.scalar(
                    select(ThesisAttempt.id)
                    .where(
                        ThesisAttempt.thesis_id == decision.thesis_id,
                        ThesisAttempt.term_id == term.id,
                        ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
                    )
                    .limit(1)
                )
                if active is not None:
                    continue
                thesis = session.get(Thesis, decision.thesis_id)
                student = session.get(Student, decision.student_id)
                if thesis is None or student is None:
                    continue
                writer.writerow(
                    [
                        ENROLMENT_TEMPLATE.id,
                        "",
                        year.code,
                        term.code,
                        call.code,
                        student.registrar_user_id or "",
                        thesis.registrar_reference or "",
                        source,
                        "",
                        "",
                        "",
                        "",
                    ]
                )
        return (
            f"tfemngr-enrolment-candidates-{term.code}-{call.code}.csv",
            buffer.getvalue().encode("utf-8"),
        )

    @staticmethod
    def _raise_command_error(exc: EligibilityCommandError | EnrolmentCommandError) -> None:
        if exc.code == "ELIGIBILITY_GRANT_FORBIDDEN":
            raise _forbidden(exc.message)
        if exc.code == "ACTIVE_TERM_ENROLMENT_EXISTS":
            raise _problem(409, ErrorCode.ACTIVE_TERM_ENROLMENT_EXISTS, exc.message)
        if exc.code == "ACTIVE_TERM_ENROLMENT_REQUIRED":
            raise _problem(409, ErrorCode.ACTIVE_TERM_ENROLMENT_REQUIRED, exc.message)
        if exc.code == "ATTEMPT_CLOSED":
            raise _problem(409, ErrorCode.ATTEMPT_CLOSED, exc.message)
        if exc.code == "STALE_ATTEMPT":
            raise _problem(409, ErrorCode.STALE_ATTEMPT, exc.message)
        if exc.code in {
            "CURRENT_DECISION_EXISTS",
            "ACTIVE_ATTEMPT_EXISTS",
            "ELIGIBILITY_REQUIRED",
            "ELIGIBILITY_CORRECTION_WINDOW_CLOSED",
        }:
            raise _conflict(exc.message)
        raise _validation(exc.field, exc.message)

    def get_term_calendar(self, actor: Actor) -> StudentTermCalendarRead:
        self._require(actor, Permission.TERM_CALENDAR_READ)
        now = utc_now()
        with self.database.read_session() as session:
            student = people_repository.get_student_by_person_id(
                session,
                actor.user.person_id,
            )
            if student is None or student.status != RecordStatus.ACTIVE.value:
                raise _forbidden("An active Student profile is required.")

            attempt = repository.get_active_attempt_for_student(session, student.id)
            decision = (
                None
                if attempt is not None
                else repository.get_current_official_decision_for_student(session, student.id)
            )
            thesis: Thesis | None = None
            term: Term | None = None
            current_call: DefenceCall | None = None
            if attempt is not None:
                thesis = session.get(Thesis, attempt.thesis_id)
                term = session.get(Term, attempt.term_id)
                current_call = session.get(DefenceCall, attempt.call_id)
            elif decision is not None:
                thesis = session.get(Thesis, decision.thesis_id)
                term = _select_calendar_term(
                    repository.list_terms_with_open_or_upcoming_window(
                        session,
                        now=now,
                    ),
                    now,
                )
            else:
                thesis = repository.get_latest_inscribed_thesis(session, student.id)
                term = _select_calendar_term(
                    repository.list_terms_with_open_or_upcoming_window(
                        session,
                        now=now,
                    ),
                    now,
                )

            if term is None:
                return StudentTermCalendarRead(
                    thesis_id=thesis.id if thesis is not None else None,
                    academic_year_id=None,
                    academic_year_code=None,
                    term_id=None,
                    term_code=None,
                    term_name=None,
                    inscription_deadline=None,
                    timezone=self.settings.timezone,
                    current_call_id=None,
                    next_action=TermCalendarAction.TO_BE_CONFIRMED,
                    calls=[],
                )

            year = repository.get_academic_year(session, term.academic_year_id)
            calls = repository.list_calls_for_term(session, term.id)
            ordinary = next(
                (call for call in calls if call.kind == DefenceCallKind.ORDINARY.value),
                None,
            )
            additional = next(
                (call for call in calls if call.kind == DefenceCallKind.ADDITIONAL.value),
                None,
            )
            ordinary_attempt = repository.get_ordinary_attempt_for_student(
                session,
                student_id=student.id,
                term_id=term.id,
            )
            visible = [ordinary] if ordinary is not None else []
            if (
                additional is not None
                and ordinary is not None
                and ordinary_attempt is not None
                and ordinary_attempt.additional_call_eligible_at is not None
            ):
                visible.append(additional)
            if current_call is None:
                current_call = _select_calendar_call(visible, now)
            elif all(call.id != current_call.id for call in visible):
                visible.append(current_call)
            visible.sort(
                key=lambda call: (
                    0 if call.kind == DefenceCallKind.ORDINARY.value else 1,
                    call.enrolment_opens_at,
                    call.id,
                )
            )

            return StudentTermCalendarRead(
                thesis_id=thesis.id if thesis is not None else None,
                academic_year_id=term.academic_year_id,
                academic_year_code=year.code if year is not None else None,
                term_id=term.id,
                term_code=term.code,
                term_name=term.name,
                inscription_deadline=term.inscription_deadline,
                timezone=self.settings.timezone,
                current_call_id=current_call.id if current_call is not None else None,
                next_action=_calendar_action(
                    now=now,
                    term=term,
                    current_call=current_call,
                    attempt=attempt,
                    decision=decision,
                ),
                calls=[
                    StudentTermCalendarCallRead(
                        call_id=call.id,
                        code=call.code,
                        name=call.name,
                        kind=DefenceCallKind(call.kind),
                        enrolment_opens_at=call.enrolment_opens_at,
                        enrolment_closes_at=call.enrolment_closes_at,
                        submission_deadline=call.submission_deadline,
                        defence_starts_on=call.defence_starts_on,
                        defence_ends_on=call.defence_ends_on,
                        is_current=current_call is not None and call.id == current_call.id,
                    )
                    for call in visible
                ],
            )

    def cancel_attempt(
        self,
        actor: Actor,
        attempt_id: str,
        payload: ThesisAttemptCancel,
        context: RequestContext,
    ) -> ThesisAttemptRead:
        self._require(actor, Permission.ENROLMENT_CANCEL)
        with self.database.write_session() as session:
            attempt = repository.get_attempt(session, attempt_id)
            if attempt is None:
                raise _not_found("The thesis attempt does not exist.")
            if attempt.version != payload.version:
                raise _stale()
            if attempt.status not in ACTIVE_ATTEMPT_STATUSES:
                raise _conflict("Only an active attempt can be cancelled.")
            attempt.status = ThesisAttemptStatus.CANCELLED.value
            attempt.cancellation_reason = payload.reason.strip()
            attempt.cancelled_at = utc_now()
            term = session.get(Term, attempt.term_id)
            year = session.get(AcademicYear, term.academic_year_id) if term is not None else None
            external_reference = (
                payload.external_reference or ""
            ).strip() or f"cancel:{attempt.id}:{attempt.version}"
            event = RegistrarEvent(
                task_id=None,
                thesis_id=attempt.thesis_id,
                student_id=attempt.student_id,
                event_type=RegistrarEventType.ENROLMENT_CANCELLED.value,
                status=RegistrarEventStatus.APPLIED.value,
                external_reference=external_reference,
                academic_year_id=year.id if year is not None else None,
                notes=attempt.cancellation_reason,
                dedupe_key=f"enrolment-cancel:{attempt.id}:{attempt.version}",
                created_by_user_id=actor.user_id,
                applied_at=utc_now(),
            )
            session.add(event)
            session.flush()
            attempt.registrar_event_id = event.id
            record_audit(
                session,
                action="enrolment.attempt.cancelled",
                entity_type="thesis_attempt",
                entity_id=attempt.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "status": attempt.status,
                    "cancellation_reason": attempt.cancellation_reason,
                    "event_id": event.id,
                },
            )
            outcome = repository.get_term_outcome(
                session,
                thesis_id=attempt.thesis_id,
                term_id=attempt.term_id,
            )
            return _attempt_read(attempt, outcome)
