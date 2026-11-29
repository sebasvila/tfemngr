"""Apply bulk inscription outcomes to existing registrar tasks."""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Role
from backend.modules.reference.models import AcademicYear
from backend.modules.registrar.import_service import register_apply_handler
from backend.modules.registrar.models import CsvImportBatch, CsvImportRow, RegistrarTask
from backend.modules.registrar.repository import get_event_for_task
from backend.modules.registrar.schemas import RegistrarTaskComplete
from backend.modules.registrar.service import RegistrarService
from backend.modules.registrar.templates import INSCRIPTION_TEMPLATE
from backend.platform.errors import ProblemException
from backend.shared.domain import (
    RecordStatus,
    RegistrarOutcome,
    RegistrarRejectionReason,
)
from backend.shared.time import utc_now


def apply_inscription(
    session: Session,
    settings: Settings,
    actor: Actor,
    batch: CsvImportBatch,
    context: RequestContext,
) -> None:
    del settings
    service = RegistrarService.transaction_only()
    rows = list(
        session.scalars(
            select(CsvImportRow)
            .where(CsvImportRow.batch_id == batch.id)
            .order_by(CsvImportRow.row_number)
        ).all()
    )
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
        task = session.get(RegistrarTask, payload.get("task_id"))
        year = session.scalar(
            select(AcademicYear).where(
                AcademicYear.code == (payload.get("academic_year_code") or "").strip()
            )
        )
        if task is None:
            failed += 1
            row.status = "INVALID"
            row.error_code = "ROW_UNKNOWN_REFERENCE"
            row.error_field = "task_id"
            row.error_message = "The registrar task does not exist."
            continue
        if year is None or year.status != RecordStatus.ACTIVE.value:
            failed += 1
            row.status = "INVALID"
            row.error_code = "ROW_UNKNOWN_REFERENCE"
            row.error_field = "academic_year_code"
            row.error_message = "The academic year does not exist or is not active."
            continue
        try:
            outcome = RegistrarOutcome((payload.get("outcome") or "").strip().upper())
            if outcome is RegistrarOutcome.REJECTED and not (
                Role.CLERK_ADMIN in actor.roles or actor.is_superuser
            ):
                raise ValueError("Bulk inscription rejection requires a clerk administrator.")
            complete = RegistrarTaskComplete(
                outcome=outcome,
                academic_year_id=year.id,
                external_reference=(payload.get("external_reference") or "").strip(),
                rejection_reason=(
                    RegistrarRejectionReason(
                        (payload.get("rejection_reason") or "").strip().upper()
                    )
                    if (payload.get("rejection_reason") or "").strip()
                    else None
                ),
                notes=(payload.get("notes") or "").strip() or None,
                version=int(payload.get("task_version") or 0),
            )
            service.complete_task_in_transaction(
                session,
                actor,
                task,
                complete,
                context,
            )
        except (ProblemException, ValueError) as exc:
            failed += 1
            row.status = "INVALID"
            if isinstance(exc, ProblemException):
                row.error_code = exc.code.value
                row.error_field = exc.errors[0].field if exc.errors else None
                row.error_message = exc.detail
            else:
                row.error_code = (
                    "ROW_REJECTION_REQUIRES_ADMIN"
                    if "clerk administrator" in str(exc)
                    else "ROW_INVALID"
                )
                row.error_message = str(exc)
            continue
        event = get_event_for_task(session, task.id)
        row.status = "APPLIED"
        row.event_id = event.id if event is not None else None
        row.task_id = task.id
        row.thesis_id = task.thesis_id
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


def register_inscription_handler() -> None:
    register_apply_handler(INSCRIPTION_TEMPLATE.id, apply_inscription)
