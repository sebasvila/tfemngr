"""Read services for eligibility decisions, attempts, and term outcomes."""

from __future__ import annotations

from backend.modules.enrolment import repository
from backend.modules.enrolment.models import (
    EligibilityDecision,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.enrolment.schemas import (
    EligibilityDecisionList,
    EligibilityDecisionRead,
    ThesisAttemptList,
    ThesisAttemptRead,
    ThesisTermOutcomeRead,
)
from backend.modules.identity.context import Actor
from backend.modules.identity.roles import Permission
from backend.modules.theses.service import ThesisService
from backend.platform.db import Database
from backend.platform.problems import forbidden as _forbidden
from backend.platform.problems import not_found as _not_found
from backend.shared.domain import (
    EligibilityResult,
    EligibilitySource,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisTermOutcomeStatus,
)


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
