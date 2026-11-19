"""Read services for eligibility decisions, attempts, and term outcomes."""

from __future__ import annotations

from sqlalchemy import select

from backend.modules.audit.service import record_audit
from backend.modules.enrolment import repository
from backend.modules.enrolment.models import (
    ACTIVE_ATTEMPT_STATUSES,
    EligibilityDecision,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.enrolment.schemas import (
    EligibilityCandidateRead,
    EligibilityDecisionList,
    EligibilityDecisionRead,
    EligibilityRunRead,
    ThesisAttemptCancel,
    ThesisAttemptList,
    ThesisAttemptRead,
    ThesisTermOutcomeRead,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.people.academic import capabilities_for_student
from backend.modules.people.models import Student
from backend.modules.reference.models import Degree
from backend.modules.registrar import repository as registrar_repository
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.modules.theses.service import ThesisService
from backend.platform.db import Database
from backend.platform.problems import conflict as _conflict
from backend.platform.problems import forbidden as _forbidden
from backend.platform.problems import not_found as _not_found
from backend.platform.problems import stale as _stale
from backend.shared.domain import (
    EligibilityResult,
    EligibilitySource,
    RecordStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.time import utc_now


def _eligibility_read(value: EligibilityDecision) -> EligibilityDecisionRead:
    return EligibilityDecisionRead(
        id=value.id,
        thesis_id=value.thesis_id,
        student_id=value.student_id,
        term_id=value.term_id,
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
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
        term_outcome=_term_outcome_read(outcome) if outcome is not None else None,
    )


class EnrolmentService:
    """Read eligibility, attempts, and term outcomes with object-level access."""

    def __init__(self, database: Database) -> None:
        self.database = database
        self.theses = ThesisService(database)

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
            theses = list(
                session.scalars(
                    select(Thesis).where(Thesis.status == ThesisStatus.INSCRIBED.value)
                ).all()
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
                if "enrol" not in capabilities_for_student(session, student.id):
                    continue
                degree_rows = list(
                    session.scalars(
                        select(ThesisDegree)
                        .where(ThesisDegree.thesis_id == thesis.id)
                        .order_by(ThesisDegree.kind, ThesisDegree.code)
                    ).all()
                )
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
                negative = session.scalar(
                    select(EligibilityDecision.id)
                    .where(
                        EligibilityDecision.thesis_id == thesis.id,
                        EligibilityDecision.term_id == term.id,
                        EligibilityDecision.superseded_by_id.is_(None),
                        EligibilityDecision.result == EligibilityResult.NOT_ELIGIBLE.value,
                    )
                    .limit(1)
                )
                if negative is not None:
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
        term_id: str,
        limit: int,
        offset: int,
    ) -> EligibilityDecisionList:
        self._require(actor, Permission.ELIGIBILITY_READ)
        with self.database.read_session() as session:
            term = repository.get_term(session, term_id)
            if term is None:
                raise _not_found("The term does not exist.")
            rows, total = repository.list_eligibility_decisions(
                session,
                term_id=term.id,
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
            items = []
            for row in rows:
                outcome = repository.get_term_outcome(
                    session,
                    thesis_id=row.thesis_id,
                    term_id=row.term_id,
                )
                items.append(_attempt_read(row, outcome))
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
                },
            )
            outcome = repository.get_term_outcome(
                session,
                thesis_id=attempt.thesis_id,
                term_id=attempt.term_id,
            )
            return _attempt_read(attempt, outcome)
