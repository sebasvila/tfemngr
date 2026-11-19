"""Apply enrolment CSV batches and maintain attempts and term outcomes."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, time

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.enrolment.models import (
    ACTIVE_ATTEMPT_STATUSES,
    EligibilityDecision,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.notifications.templates import LATE_ENROLMENT_ACCEPTED_TEMPLATE
from backend.modules.notifications.workflow import notify_student
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Student
from backend.modules.reference.models import AcademicYear, DefenceCall, Term
from backend.modules.registrar.csv_imports import ImportValidator
from backend.modules.registrar.import_service import register_apply_handler
from backend.modules.registrar.models import (
    CsvImportBatch,
    CsvImportRow,
    RegistrarEvent,
    RegistrarTask,
    RegistrarTaskItem,
)
from backend.modules.registrar.service import (
    create_task_item_in_transaction,
    update_task_item_status,
)
from backend.modules.registrar.templates import ENROLMENT_TEMPLATE
from backend.modules.theses.models import Thesis
from backend.shared.domain import (
    DefenceCallKind,
    EligibilityResult,
    EligibilitySource,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskItemStatus,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.time import utc_now


class EnrolmentApplyError(Exception):
    """An expected row failure during enrolment apply."""

    def __init__(self, code: str, field: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message


def _scope(
    session: Session,
    payload: dict[str, str | None],
) -> tuple[AcademicYear, Term, Student, Thesis, DefenceCall]:
    year = session.scalar(
        select(AcademicYear).where(
            AcademicYear.code == (payload.get("academic_year_code") or "").strip()
        )
    )
    if year is None:
        raise EnrolmentApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "academic_year_code",
            "The academic year does not exist.",
        )
    term = session.scalar(
        select(Term).where(
            Term.academic_year_id == year.id,
            Term.code == (payload.get("term_code") or "").strip(),
        )
    )
    if term is None:
        raise EnrolmentApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "term_code",
            "The term does not exist.",
        )
    student = people_repository.get_student_by_registrar_user_id(
        session,
        (payload.get("student_registrar_user_id") or "").strip(),
    )
    if student is None:
        raise EnrolmentApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "student_registrar_user_id",
            "The student does not exist.",
        )
    thesis = session.scalar(
        select(Thesis).where(
            Thesis.registrar_reference == (payload.get("thesis_registrar_reference") or "").strip()
        )
    )
    if thesis is None:
        raise EnrolmentApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "thesis_registrar_reference",
            "The thesis does not exist.",
        )
    call = session.scalar(
        select(DefenceCall).where(
            DefenceCall.term_id == term.id,
            DefenceCall.code == (payload.get("call_code") or "").strip(),
        )
    )
    if call is None:
        raise EnrolmentApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "call_code",
            "The call does not exist.",
        )
    return year, term, student, thesis, call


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
            status=ThesisTermOutcomeStatus.PENDING.value,
            source_attempt_id=attempt.id,
        )
        session.add(outcome)
        session.flush()
    elif outcome.source_attempt_id is None:
        outcome.source_attempt_id = attempt.id
    return outcome


def _enrolled_at(value: str | None) -> datetime:
    if not value:
        raise EnrolmentApplyError("ROW_INVALID", "enrolled_on", "enrolled_on is required.")
    return datetime.combine(date.fromisoformat(value), time.min, tzinfo=UTC)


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


def _reconcile_eligibility(
    session: Session,
    *,
    thesis: Thesis,
    term: Term,
    student: Student,
    event: RegistrarEvent,
) -> None:
    """Record an application reconciliation when no official result exists."""
    current = session.scalar(
        select(EligibilityDecision.id)
        .where(
            EligibilityDecision.thesis_id == thesis.id,
            EligibilityDecision.term_id == term.id,
            EligibilityDecision.superseded_by_id.is_(None),
        )
        .limit(1)
    )
    if current is not None:
        return
    session.add(
        EligibilityDecision(
            thesis_id=thesis.id,
            student_id=student.id,
            term_id=term.id,
            result=EligibilityResult.ELIGIBLE.value,
            source=EligibilitySource.REGISTRAR_ENROLMENT_RECONCILIATION.value,
            reason_code="ENROLMENT_CONFIRMED",
            external_reference=event.external_reference,
            decided_at=event.applied_at or utc_now(),
            reconciliation_event_id=event.id,
            student_visible=False,
        )
    )
    session.flush()


def _apply_row(
    session: Session,
    actor: Actor,
    context: RequestContext,
    *,
    task: RegistrarTask,
    row: CsvImportRow,
    item: RegistrarTaskItem | None,
    payload: dict[str, str | None],
) -> None:
    year, term, student, thesis, call = _scope(session, payload)
    source = ThesisAttemptEnrolmentSource((payload.get("enrolment_source") or "").strip().upper())
    is_late = source is ThesisAttemptEnrolmentSource.LATE_ORDINARY
    is_additional = source is ThesisAttemptEnrolmentSource.ADDITIONAL
    if call.kind == DefenceCallKind.ORDINARY.value:
        if is_additional:
            raise EnrolmentApplyError(
                "ROW_MISMATCH",
                "call_code",
                "An additional enrolment requires the additional call.",
            )
    elif not is_additional:
        raise EnrolmentApplyError(
            "ROW_MISMATCH",
            "call_code",
            "The additional call accepts only additional enrolments.",
        )
    if is_additional:
        ordinary = _ordinary_attempt(
            session,
            thesis_id=thesis.id,
            term_id=term.id,
        )
        if ordinary is None:
            raise EnrolmentApplyError(
                "ROW_MISMATCH",
                "enrolment_source",
                "An ordinary attempt is required before additional enrolment.",
            )
        if ordinary.status in ACTIVE_ATTEMPT_STATUSES:
            raise EnrolmentApplyError(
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
        if attempt.status == ThesisAttemptStatus.CANCELLED.value:
            if Permission.ENROLMENT_CANCEL not in actor.permissions:
                raise EnrolmentApplyError(
                    "ROW_RECONCILIATION_REQUIRED",
                    "external_reference",
                    "Re-enrolment after cancellation requires a privileged correction.",
                )
            reactivating = True
        elif attempt.status in ACTIVE_ATTEMPT_STATUSES:
            raise EnrolmentApplyError(
                "ROW_MISMATCH",
                "external_reference",
                "An active attempt already exists for this call.",
            )
        else:
            raise EnrolmentApplyError(
                "ROW_MISMATCH",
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
        raise EnrolmentApplyError(
            "ROW_MISMATCH",
            "external_reference",
            "Another active attempt exists for this term.",
        )

    event = RegistrarEvent(
        task_id=task.id,
        item_id=item.id if item is not None else None,
        thesis_id=thesis.id,
        student_id=student.id,
        event_type=RegistrarEventType.ENROLMENT_CONFIRMED.value,
        status=RegistrarEventStatus.APPLIED.value,
        external_reference=(payload.get("external_reference") or "").strip(),
        academic_year_id=year.id,
        notes=(payload.get("late_reason") or "").strip() or None,
        dedupe_key=f"csv:{ENROLMENT_TEMPLATE.id}:{payload.get('external_reference')}",
        created_by_user_id=actor.user_id,
        applied_at=utc_now(),
    )
    session.add(event)
    session.flush()
    _reconcile_eligibility(
        session,
        thesis=thesis,
        term=term,
        student=student,
        event=event,
    )

    late_reason = (payload.get("late_reason") or "").strip() or None
    confirmed_at = _enrolled_at(payload.get("enrolled_on"))
    if attempt is None:
        attempt = ThesisAttempt(
            thesis_id=thesis.id,
            student_id=student.id,
            term_id=term.id,
            call_id=call.id,
            status=ThesisAttemptStatus.ENROLLED.value,
            enrolment_source=source.value,
            enrolment_confirmed_at=confirmed_at,
            registrar_event_id=event.id,
            late_reason=late_reason if is_late else None,
            late_confirmation_reference=(
                (payload.get("external_reference") or "").strip() if is_late else None
            ),
        )
        session.add(attempt)
        session.flush()
    else:
        attempt.status = ThesisAttemptStatus.ENROLLED.value
        attempt.enrolment_source = source.value
        attempt.enrolment_confirmed_at = confirmed_at
        attempt.registrar_event_id = event.id
        attempt.cancellation_reason = None
        attempt.late_reason = late_reason if is_late else None
        attempt.late_confirmation_reference = (
            (payload.get("external_reference") or "").strip() if is_late else None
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
    if is_late:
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
    row.status = "APPLIED"
    row.event_id = event.id
    row.person_id = student.person_id
    row.student_id = student.id
    row.thesis_id = thesis.id
    row.term_id = term.id
    row.call_id = call.id
    if item is not None:
        item.event_id = event.id
        update_task_item_status(
            session,
            item,
            status=RegistrarTaskItemStatus.APPLIED,
            event_id=event.id,
            actor_user_id=actor.user_id,
            request_id=context.request_id,
            ip_address=context.ip_address,
        )


def apply_enrolment(
    session: Session,
    settings: Settings,
    actor: Actor,
    batch: CsvImportBatch,
    context: RequestContext,
) -> None:
    del settings
    task = RegistrarTask(
        task_type=RegistrarTaskType.ENROLMENT_IMPORT.value,
        status=RegistrarTaskStatus.PENDING.value,
        dedupe_key=f"csv-import:{batch.id}",
    )
    session.add(task)
    session.flush()
    batch.task_id = task.id
    record_audit(
        session,
        action="registrar.task.created",
        entity_type="registrar_task",
        entity_id=task.id,
        actor_user_id=actor.user_id,
        request_id=context.request_id,
        ip_address=context.ip_address,
        after={"batch_id": batch.id, "task_type": task.task_type},
    )

    rows = list(
        session.scalars(
            select(CsvImportRow)
            .where(CsvImportRow.batch_id == batch.id)
            .order_by(CsvImportRow.row_number)
        ).all()
    )
    validator = ImportValidator(session, ENROLMENT_TEMPLATE)
    applied = 0
    no_ops = 0
    failed = 0
    for row in rows:
        payload = json.loads(row.payload_json)
        item = None
        item_type = (
            RegistrarTaskItemType.LATE_ENROLMENT
            if (payload.get("enrolment_source") or "").strip().upper() == "LATE_ORDINARY"
            else RegistrarTaskItemType.ENROLMENT_CONFIRMATION
        )
        if row.external_reference:
            item = create_task_item_in_transaction(
                session,
                task,
                item_type=item_type,
                external_reference=row.external_reference,
                csv_row_id=row.id,
                thesis_id=row.thesis_id,
                student_id=row.student_id,
                person_id=row.person_id,
                term_id=row.term_id,
                call_id=row.call_id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
        if row.status == "INVALID":
            failed += 1
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.FAILED,
                    error_code=row.error_code,
                    error_message=row.error_message,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue
        if row.status == "NO_OP":
            no_ops += 1
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.NO_OP,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue

        outcome = validator.validate([(row.row_number, payload)])[0]
        if outcome.status == "INVALID":
            failed += 1
            row.status = "INVALID"
            row.error_code = outcome.error_code
            row.error_field = outcome.error_field
            row.error_message = outcome.error_message
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.FAILED,
                    error_code=outcome.error_code,
                    error_message=outcome.error_message,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue
        if outcome.status == "NO_OP":
            no_ops += 1
            row.status = "NO_OP"
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.NO_OP,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue
        try:
            _apply_row(
                session,
                actor,
                context,
                task=task,
                row=row,
                item=item,
                payload=payload,
            )
        except EnrolmentApplyError as exc:
            failed += 1
            row.status = "INVALID"
            row.error_code = exc.code
            row.error_field = exc.field
            row.error_message = exc.message
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.FAILED,
                    error_code=exc.code,
                    error_message=exc.message,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue
        applied += 1

    batch.applied_count = applied
    batch.valid_count = applied + no_ops
    batch.invalid_count = failed
    batch.status = "APPLIED"
    batch.applied_at = utc_now()
    task.completed_by_user_id = actor.user_id
    task.completed_at = utc_now()
    if applied or no_ops:
        task.status = RegistrarTaskStatus.COMPLETED.value
    elif failed:
        task.status = RegistrarTaskStatus.FAILED.value
    else:
        task.status = RegistrarTaskStatus.COMPLETED.value
    record_audit(
        session,
        action="registrar.import.applied",
        entity_type="csv_import_batch",
        entity_id=batch.id,
        actor_user_id=actor.user_id,
        request_id=context.request_id,
        ip_address=context.ip_address,
        after={
            "template_id": batch.template_id,
            "status": batch.status,
            "applied_count": applied,
            "no_op_count": no_ops,
            "failed_count": failed,
        },
    )


def register_enrolment_handler() -> None:
    register_apply_handler(ENROLMENT_TEMPLATE.id, apply_enrolment)
