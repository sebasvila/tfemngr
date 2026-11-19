"""Apply official eligibility CSV batches and queue student notices."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.enrolment.models import EligibilityDecision
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.notifications.templates import (
    ELIGIBILITY_CONFIRMED_TEMPLATE,
    ELIGIBILITY_CORRECTION_TEMPLATE,
)
from backend.modules.notifications.workflow import notify_student
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Student
from backend.modules.reference.models import AcademicYear, Term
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
from backend.modules.registrar.templates import ELIGIBILITY_TEMPLATE
from backend.modules.theses.models import Thesis
from backend.shared.domain import (
    EligibilityResult,
    EligibilitySource,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskItemStatus,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
)
from backend.shared.time import utc_now


class EligibilityApplyError(Exception):
    """An expected row failure during eligibility apply."""

    def __init__(self, code: str, field: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message


def _scope(
    session: Session,
    payload: dict[str, str | None],
) -> tuple[AcademicYear, Term, Student, Thesis]:
    year_code = (payload.get("academic_year_code") or "").strip()
    term_code = (payload.get("term_code") or "").strip()
    year = session.scalar(select(AcademicYear).where(AcademicYear.code == year_code))
    if year is None:
        raise EligibilityApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "academic_year_code",
            "The academic year does not exist.",
        )
    term = session.scalar(
        select(Term).where(
            Term.academic_year_id == year.id,
            Term.code == term_code,
        )
    )
    if term is None:
        raise EligibilityApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "term_code",
            "The term does not exist.",
        )
    student = people_repository.get_student_by_registrar_user_id(
        session,
        (payload.get("student_registrar_user_id") or "").strip(),
    )
    if student is None:
        raise EligibilityApplyError(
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
        raise EligibilityApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "thesis_registrar_reference",
            "The thesis does not exist.",
        )
    return year, term, student, thesis


def _decided_at(value: str | None) -> datetime:
    if not value:
        raise EligibilityApplyError("ROW_INVALID", "decided_on", "decided_on is required.")
    return datetime.combine(date.fromisoformat(value), time.min, tzinfo=UTC)


def _format_school(value: datetime, timezone: str) -> str:
    return value.astimezone(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M")


def _reason_text(payload: dict[str, str | None]) -> str:
    text = (payload.get("reason_text") or "").strip()
    if text:
        return text
    code = (payload.get("reason_code") or "").strip().upper()
    return code.replace("_", " ").lower() or "—"


def _notify_result(
    session: Session,
    settings: Settings,
    actor: Actor,
    context: RequestContext,
    *,
    decision: EligibilityDecision,
    thesis: Thesis,
    term: Term,
    result: EligibilityResult,
    previous: EligibilityDecision | None,
    reason: str,
) -> None:
    previously_notified = (
        previous is not None
        and previous.result == EligibilityResult.ELIGIBLE.value
        and previous.notified_at is not None
    )
    if result is EligibilityResult.ELIGIBLE:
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
        "term": f"{term.code} — {term.name}",
        "inscription_deadline": _format_school(term.inscription_deadline, settings.timezone),
        "enrolment_opens_at": _format_school(term.enrolment_opens_at, settings.timezone),
        "enrolment_closes_at": _format_school(term.enrolment_closes_at, settings.timezone),
        "reason": reason,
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


def _apply_row(
    session: Session,
    settings: Settings,
    actor: Actor,
    context: RequestContext,
    *,
    task: RegistrarTask,
    row: CsvImportRow,
    item: RegistrarTaskItem | None,
    payload: dict[str, str | None],
) -> None:
    year, term, student, thesis = _scope(session, payload)
    result = EligibilityResult((payload.get("result") or "").strip().upper())
    supersedes = (payload.get("supersedes_external_reference") or "").strip() or None
    current = session.scalar(
        select(EligibilityDecision)
        .where(
            EligibilityDecision.thesis_id == thesis.id,
            EligibilityDecision.term_id == term.id,
            EligibilityDecision.superseded_by_id.is_(None),
        )
        .order_by(
            EligibilityDecision.decided_at.desc(),
            EligibilityDecision.created_at.desc(),
            EligibilityDecision.id.desc(),
        )
        .limit(1)
    )
    previous = None
    if supersedes:
        previous = session.scalar(
            select(EligibilityDecision).where(EligibilityDecision.external_reference == supersedes)
        )
        if previous is None or previous.thesis_id != thesis.id or previous.term_id != term.id:
            raise EligibilityApplyError(
                "ROW_UNKNOWN_REFERENCE",
                "supersedes_external_reference",
                "The superseded decision does not exist for this thesis and term.",
            )
        if previous.superseded_by_id is not None:
            raise EligibilityApplyError(
                "ROW_REFERENCE_CONFLICT",
                "supersedes_external_reference",
                "The superseded decision has already been replaced.",
            )
        if current is None or current.id != previous.id:
            raise EligibilityApplyError(
                "ROW_SUPERSEDES_REQUIRED",
                "supersedes_external_reference",
                "Only the current decision can be superseded.",
            )
    elif current is not None:
        raise EligibilityApplyError(
            "ROW_SUPERSEDES_REQUIRED",
            "supersedes_external_reference",
            "A current decision exists and must be superseded.",
        )

    event = RegistrarEvent(
        task_id=task.id,
        item_id=item.id if item is not None else None,
        thesis_id=thesis.id,
        student_id=student.id,
        event_type=RegistrarEventType.ELIGIBILITY_RECORDED.value,
        status=RegistrarEventStatus.APPLIED.value,
        external_reference=(payload.get("external_reference") or "").strip(),
        academic_year_id=year.id,
        notes=(payload.get("reason_text") or "").strip() or None,
        dedupe_key=f"csv:{ELIGIBILITY_TEMPLATE.id}:{payload.get('external_reference')}",
        created_by_user_id=actor.user_id,
        applied_at=utc_now(),
    )
    session.add(event)
    session.flush()
    decision = EligibilityDecision(
        thesis_id=thesis.id,
        student_id=student.id,
        term_id=term.id,
        result=result.value,
        source=EligibilitySource.REGISTRAR_RESULT.value,
        reason_code=(payload.get("reason_code") or "").strip().upper() or None,
        reason_text=(payload.get("reason_text") or "").strip() or None,
        external_reference=(payload.get("external_reference") or "").strip(),
        decided_at=_decided_at(payload.get("decided_on")),
        event_id=event.id,
        student_visible=True,
    )
    session.add(decision)
    session.flush()
    if previous is not None:
        previous.superseded_by_id = decision.id
    _notify_result(
        session,
        settings,
        actor,
        context,
        decision=decision,
        thesis=thesis,
        term=term,
        result=result,
        previous=previous,
        reason=_reason_text(payload),
    )
    row.status = "APPLIED"
    row.event_id = event.id
    row.person_id = student.person_id
    row.student_id = student.id
    row.thesis_id = thesis.id
    row.term_id = term.id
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


def apply_eligibility(
    session: Session,
    settings: Settings,
    actor: Actor,
    batch: CsvImportBatch,
    context: RequestContext,
) -> None:
    task = RegistrarTask(
        task_type=RegistrarTaskType.ELIGIBILITY_IMPORT.value,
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
    validator = ImportValidator(session, ELIGIBILITY_TEMPLATE)
    applied = 0
    no_ops = 0
    failed = 0
    for row in rows:
        payload = json.loads(row.payload_json)
        item = None
        if row.external_reference:
            item = create_task_item_in_transaction(
                session,
                task,
                item_type=RegistrarTaskItemType.ELIGIBILITY_RESULT,
                external_reference=row.external_reference,
                csv_row_id=row.id,
                thesis_id=row.thesis_id,
                student_id=row.student_id,
                person_id=row.person_id,
                term_id=row.term_id,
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
                settings,
                actor,
                context,
                task=task,
                row=row,
                item=item,
                payload=payload,
            )
        except EligibilityApplyError as exc:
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


def register_eligibility_handler() -> None:
    register_apply_handler(ELIGIBILITY_TEMPLATE.id, apply_eligibility)
