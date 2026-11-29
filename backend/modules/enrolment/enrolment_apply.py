"""Apply enrolment CSV batches and maintain attempts and term outcomes."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, time

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.enrolment.commands import (
    EnrolmentCommandError as EnrolmentApplyError,
)
from backend.modules.enrolment.commands import confirm_enrolment_attempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Student
from backend.modules.reference.models import AcademicYear, DefenceCall, Term
from backend.modules.registrar.csv_imports import ImportValidator
from backend.modules.registrar.import_service import register_apply_handler
from backend.modules.registrar.models import CsvImportBatch, CsvImportRow
from backend.modules.registrar.templates import ENROLMENT_TEMPLATE
from backend.modules.theses.models import Thesis
from backend.shared.domain import ThesisAttemptEnrolmentSource
from backend.shared.time import utc_now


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


def _enrolled_at(value: str | None) -> datetime:
    if not value:
        raise EnrolmentApplyError("ROW_INVALID", "enrolled_on", "enrolled_on is required.")
    return datetime.combine(date.fromisoformat(value), time.min, tzinfo=UTC)


def _apply_row(
    session: Session,
    actor: Actor,
    context: RequestContext,
    *,
    row: CsvImportRow,
    payload: dict[str, str | None],
) -> None:
    year, term, student, thesis, call = _scope(session, payload)
    source = ThesisAttemptEnrolmentSource((payload.get("enrolment_source") or "").strip().upper())
    if (payload.get("supersedes_external_reference") or "").strip():
        raise EnrolmentApplyError(
            "ROW_CORRECTION_REQUIRES_SINGULAR",
            "supersedes_external_reference",
            "Bulk enrolment cannot reactivate or correct an attempt; "
            "use the Registrar actions panel.",
        )
    event, _attempt, _reactivating = confirm_enrolment_attempt(
        session,
        actor,
        context,
        thesis=thesis,
        student=student,
        year=year,
        term=term,
        call=call,
        source=source,
        external_reference=(payload.get("external_reference") or "").strip(),
        enrolled_at=_enrolled_at(payload.get("enrolled_on")),
        late_reason=payload.get("late_reason"),
    )
    row.status = "APPLIED"
    row.event_id = event.id
    row.person_id = student.person_id
    row.student_id = student.id
    row.thesis_id = thesis.id
    row.term_id = term.id
    row.call_id = call.id


def apply_enrolment(
    session: Session,
    settings: Settings,
    actor: Actor,
    batch: CsvImportBatch,
    context: RequestContext,
) -> None:
    del settings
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
        if row.status == "INVALID":
            failed += 1
            continue
        if row.status == "NO_OP":
            no_ops += 1
            continue

        outcome = validator.validate([(row.row_number, payload)])[0]
        if outcome.status == "INVALID":
            failed += 1
            row.status = "INVALID"
            row.error_code = outcome.error_code
            row.error_field = outcome.error_field
            row.error_message = outcome.error_message
            continue
        if outcome.status == "NO_OP":
            no_ops += 1
            row.status = "NO_OP"
            continue
        try:
            _apply_row(
                session,
                actor,
                context,
                row=row,
                payload=payload,
            )
        except EnrolmentApplyError as exc:
            failed += 1
            row.status = "INVALID"
            row.error_code = exc.code
            row.error_field = exc.field
            row.error_message = exc.message
            continue
        applied += 1

    batch.applied_count = applied
    batch.valid_count = applied + no_ops
    batch.invalid_count = failed
    batch.status = "APPLIED"
    batch.applied_at = utc_now()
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
