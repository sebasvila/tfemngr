"""CSV import upload, dry-run, retention, and apply-handler boundary."""

from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import json
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.registrar.csv_imports import (
    CsvFileError,
    ImportValidator,
    detect_template,
    parse_csv,
)
from backend.modules.registrar.models import CsvImportBatch, CsvImportRow
from backend.modules.registrar.schemas import (
    CsvImportBatchDetail,
    CsvImportBatchList,
    CsvImportBatchRead,
    CsvImportRowRead,
    CsvTemplateList,
    CsvTemplateRead,
)
from backend.modules.registrar.templates import (
    IMPORT_PERMISSIONS,
    TEMPLATES,
    TEMPLATES_BY_ID,
    CsvTemplate,
)
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException
from backend.platform.problems import conflict, forbidden, not_found, validation
from backend.shared.text_limits import FILE_MAX_CHARS, PAGE_MAX_CHARS
from backend.shared.time import utc_now

ApplyHandler = Callable[
    [Session, Settings, Actor, CsvImportBatch, RequestContext],
    None,
]
_APPLY_HANDLERS: dict[str, ApplyHandler] = {}


def register_apply_handler(template_id: str, handler: ApplyHandler) -> None:
    """Register a domain apply handler for one template."""

    if template_id not in TEMPLATES_BY_ID:
        raise ValueError(f"unknown CSV template: {template_id}")
    _APPLY_HANDLERS[template_id] = handler


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _template_read(template: CsvTemplate) -> CsvTemplateRead:
    return CsvTemplateRead(
        id=template.id,
        filename=template.filename,
        permission=template.permission.value,
        columns=list(template.columns),
    )


def _row_read(row: CsvImportRow) -> CsvImportRowRead:
    return CsvImportRowRead(
        id=row.id,
        batch_id=row.batch_id,
        row_number=row.row_number,
        external_reference=row.external_reference,
        task_id=row.task_id,
        status=row.status,
        error_code=row.error_code,
        error_field=row.error_field,
        error_message=row.error_message,
        thesis_id=row.thesis_id,
        student_id=row.student_id,
        teacher_id=row.teacher_id,
        person_id=row.person_id,
        term_id=row.term_id,
        call_id=row.call_id,
        event_id=row.event_id,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _batch_read(batch: CsvImportBatch) -> CsvImportBatchRead:
    return CsvImportBatchRead(
        id=batch.id,
        template_id=batch.template_id,
        status=batch.status,
        file_name=batch.file_name,
        checksum=batch.checksum,
        file_size=batch.file_size,
        row_count=batch.row_count,
        valid_count=batch.valid_count,
        invalid_count=batch.invalid_count,
        applied_count=batch.applied_count,
        uploaded_by_user_id=batch.uploaded_by_user_id,
        task_id=batch.task_id,
        error_code=batch.error_code,
        error_message=batch.error_message,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        applied_at=batch.applied_at,
    )


class RegistrarImportService:
    """Clerk-facing CSV import transport and dry-run service."""

    def __init__(self, database: Database, settings: Settings) -> None:
        self.database = database
        self.settings = settings

    def _require_any(self, actor: Actor) -> None:
        if not any(permission in actor.permissions for permission in IMPORT_PERMISSIONS):
            raise forbidden()

    def _require_template(self, actor: Actor, template: CsvTemplate) -> None:
        if template.permission not in actor.permissions:
            raise forbidden()

    def _allowed_template_ids(self, actor: Actor) -> set[str]:
        self._require_any(actor)
        return {template.id for template in TEMPLATES if template.permission in actor.permissions}

    def list_templates(self, actor: Actor) -> CsvTemplateList:
        allowed = self._allowed_template_ids(actor)
        return CsvTemplateList(
            items=[_template_read(template) for template in TEMPLATES if template.id in allowed]
        )

    def download_template(self, actor: Actor, template_id: str) -> tuple[str, bytes]:
        template = TEMPLATES_BY_ID.get(template_id)
        if template is None:
            raise not_found("The CSV template does not exist.")
        self._require_template(actor, template)
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(template.columns)
        return template.filename, buffer.getvalue().encode("utf-8")

    def upload(
        self,
        actor: Actor,
        *,
        file_name: str,
        raw: bytes,
        context: RequestContext,
    ) -> CsvImportBatchDetail:
        self._require_any(actor)
        checksum = _sha256(raw)
        try:
            template = detect_template(raw)
        except CsvFileError as exc:
            raise validation(
                "file",
                exc.message,
                detail=f"{exc.code}: {exc.message}",
            ) from exc
        self._require_template(actor, template)

        with self.database.read_session() as session:
            existing = session.scalar(
                select(CsvImportBatch).where(
                    CsvImportBatch.template_id == template.id,
                    CsvImportBatch.checksum == checksum,
                )
            )
            if existing is not None:
                return self._detail(session, existing)

        try:
            parsed = parse_csv(raw, template)
        except CsvFileError as exc:
            return self._reject(actor, template, file_name, raw, context, exc)

        with self.database.write_session() as session:
            existing = session.scalar(
                select(CsvImportBatch).where(
                    CsvImportBatch.template_id == template.id,
                    CsvImportBatch.checksum == checksum,
                )
            )
            if existing is not None:
                return self._detail(session, existing)

            batch = CsvImportBatch(
                template_id=template.id,
                status="VALIDATED",
                file_name=_safe_file_name(file_name),
                checksum=checksum,
                file_size=len(raw),
                row_count=len(parsed.rows),
                uploaded_by_user_id=actor.user_id,
            )
            session.add(batch)
            session.flush()
            outcomes = ImportValidator(session, template).validate(parsed.rows)
            for outcome in outcomes:
                session.add(
                    CsvImportRow(
                        batch_id=batch.id,
                        row_number=outcome.row_number,
                        external_reference=outcome.external_reference,
                        task_id=outcome.links.task_id,
                        payload_json=json.dumps(
                            outcome.payload,
                            sort_keys=True,
                            ensure_ascii=False,
                        ),
                        status=outcome.status,
                        error_code=outcome.error_code,
                        error_field=outcome.error_field,
                        error_message=(
                            outcome.error_message[:PAGE_MAX_CHARS]
                            if outcome.error_message is not None
                            else None
                        ),
                        thesis_id=outcome.links.thesis_id,
                        student_id=outcome.links.student_id,
                        teacher_id=outcome.links.teacher_id,
                        person_id=outcome.links.person_id,
                        term_id=outcome.links.term_id,
                        call_id=outcome.links.call_id,
                    )
                )
            batch.valid_count = sum(
                1 for outcome in outcomes if outcome.status in {"VALID", "NO_OP"}
            )
            batch.invalid_count = sum(1 for outcome in outcomes if outcome.status == "INVALID")
            raw_path = self._write_raw_file(batch.id, raw)
            batch.raw_file_path = str(raw_path)
            record_audit(
                session,
                action="registrar.import.validated",
                entity_type="csv_import_batch",
                entity_id=batch.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "template_id": batch.template_id,
                    "status": batch.status,
                    "row_count": batch.row_count,
                    "valid_count": batch.valid_count,
                    "invalid_count": batch.invalid_count,
                },
            )
            return self._detail(session, batch)

    def list_batches(
        self,
        actor: Actor,
        *,
        template_id: str | None,
        status: str | None,
        limit: int,
        offset: int,
    ) -> CsvImportBatchList:
        allowed = self._allowed_template_ids(actor)
        if template_id is not None:
            if template_id not in allowed:
                raise forbidden()
            allowed = {template_id}
        conditions: list[Any] = [CsvImportBatch.template_id.in_(allowed)]
        if status is not None:
            conditions.append(CsvImportBatch.status == status)
        with self.database.read_session() as session:
            total = (
                session.scalar(select(func.count()).select_from(CsvImportBatch).where(*conditions))
                or 0
            )
            rows = list(
                session.scalars(
                    select(CsvImportBatch)
                    .where(*conditions)
                    .order_by(CsvImportBatch.created_at.desc(), CsvImportBatch.id)
                    .limit(limit)
                    .offset(offset)
                ).all()
            )
            return CsvImportBatchList(
                items=[_batch_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_batch(self, actor: Actor, batch_id: str) -> CsvImportBatchDetail:
        with self.database.read_session() as session:
            batch = session.get(CsvImportBatch, batch_id)
            if batch is None:
                raise not_found("The import batch does not exist.")
            self._require_template(actor, self._template_for_batch(batch))
            return self._detail(session, batch)

    def apply_batch(
        self,
        actor: Actor,
        batch_id: str,
        context: RequestContext,
    ) -> CsvImportBatchDetail:
        with self.database.write_session() as session:
            batch = session.get(CsvImportBatch, batch_id)
            if batch is None:
                raise not_found("The import batch does not exist.")
            template = self._template_for_batch(batch)
            self._require_template(actor, template)
            if batch.status != "VALIDATED":
                raise conflict("Only a validated import batch can be applied.")
            handler = _APPLY_HANDLERS.get(template.id)
            if handler is None:
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.IMPORT_HANDLER_NOT_READY,
                    detail="The apply handler for this template is not registered yet.",
                )
            raw_path = batch.raw_file_path
            handler(session, self.settings, actor, batch, context)
            batch.raw_file_path = None
            detail = self._detail(session, batch)
        if raw_path:
            Path(raw_path).unlink(missing_ok=True)
        return detail

    def discard_batch(
        self,
        actor: Actor,
        batch_id: str,
        context: RequestContext,
    ) -> CsvImportBatchDetail:
        with self.database.write_session() as session:
            batch = session.get(CsvImportBatch, batch_id)
            if batch is None:
                raise not_found("The import batch does not exist.")
            self._require_template(actor, self._template_for_batch(batch))
            if batch.status != "VALIDATED":
                raise conflict("Only a validated import batch can be discarded.")
            self._delete_raw_file(batch)
            batch.status = "DISCARDED"
            batch.raw_file_path = None
            record_audit(
                session,
                action="registrar.import.discarded",
                entity_type="csv_import_batch",
                entity_id=batch.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"status": batch.status},
            )
            return self._detail(session, batch)

    def error_report(self, actor: Actor, batch_id: str) -> tuple[str, bytes]:
        with self.database.read_session() as session:
            batch = session.get(CsvImportBatch, batch_id)
            if batch is None:
                raise not_found("The import batch does not exist.")
            self._require_template(actor, self._template_for_batch(batch))
            rows = list(
                session.scalars(
                    select(CsvImportRow)
                    .where(CsvImportRow.batch_id == batch.id)
                    .order_by(CsvImportRow.row_number)
                ).all()
            )
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(
            [
                "row_number",
                "external_reference",
                "status",
                "error_code",
                "error_field",
                "error_message",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row.row_number,
                    row.external_reference or "",
                    row.status,
                    row.error_code or "",
                    row.error_field or "",
                    row.error_message or "",
                ]
            )
        return f"{batch.id}-errors.csv", buffer.getvalue().encode("utf-8")

    def _reject(
        self,
        actor: Actor,
        template: CsvTemplate,
        file_name: str,
        raw: bytes,
        context: RequestContext,
        error: CsvFileError,
    ) -> CsvImportBatchDetail:
        checksum = _sha256(raw)
        with self.database.write_session() as session:
            existing = session.scalar(
                select(CsvImportBatch).where(
                    CsvImportBatch.template_id == template.id,
                    CsvImportBatch.checksum == checksum,
                )
            )
            if existing is not None:
                return self._detail(session, existing)
            batch = CsvImportBatch(
                template_id=template.id,
                status="REJECTED",
                file_name=_safe_file_name(file_name),
                checksum=checksum,
                file_size=len(raw),
                uploaded_by_user_id=actor.user_id,
                error_code=error.code,
                error_message=error.message[:PAGE_MAX_CHARS],
            )
            session.add(batch)
            session.flush()
            record_audit(
                session,
                action="registrar.import.rejected",
                entity_type="csv_import_batch",
                entity_id=batch.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "template_id": batch.template_id,
                    "status": batch.status,
                    "error_code": batch.error_code,
                },
            )
            return self._detail(session, batch)

    def _detail(self, session: Session, batch: CsvImportBatch) -> CsvImportBatchDetail:
        rows = list(
            session.scalars(
                select(CsvImportRow)
                .where(CsvImportRow.batch_id == batch.id)
                .order_by(CsvImportRow.row_number)
            ).all()
        )
        base = _batch_read(batch)
        return CsvImportBatchDetail(
            **base.model_dump(),
            rows=[_row_read(row) for row in rows],
        )

    @staticmethod
    def _template_for_batch(batch: CsvImportBatch) -> CsvTemplate:
        template = TEMPLATES_BY_ID.get(batch.template_id)
        if template is None:
            raise not_found("The import template does not exist.")
        return template

    def _write_raw_file(self, batch_id: str, raw: bytes) -> Path:
        directory = Path(self.settings.runtime_dir) / "registrar-imports"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{batch_id}.csv"
        path.write_bytes(raw)
        with contextlib.suppress(OSError):
            path.chmod(0o600)
        return path

    @staticmethod
    def _delete_raw_file(batch: CsvImportBatch) -> None:
        if not batch.raw_file_path:
            return
        Path(batch.raw_file_path).unlink(missing_ok=True)


def _safe_file_name(value: str) -> str:
    name = Path(value or "upload.csv").name
    return (name or "upload.csv")[:FILE_MAX_CHARS]


def prune_abandoned_import_files(
    database: Database,
    *,
    hours: int = 24,
    now: datetime | None = None,
) -> int:
    """Discard validated batches whose staged file expired without apply."""

    cutoff = (now or utc_now()) - timedelta(hours=hours)
    removed = 0
    with database.write_session() as session:
        batches = list(
            session.scalars(
                select(CsvImportBatch).where(
                    CsvImportBatch.status == "VALIDATED",
                    CsvImportBatch.raw_file_path.is_not(None),
                    CsvImportBatch.updated_at < cutoff,
                )
            ).all()
        )
        for batch in batches:
            if batch.raw_file_path:
                Path(batch.raw_file_path).unlink(missing_ok=True)
            batch.raw_file_path = None
            batch.status = "DISCARDED"
            record_audit(
                session,
                action="registrar.import.expired",
                entity_type="csv_import_batch",
                entity_id=batch.id,
                actor_user_id=None,
                request_id=None,
                ip_address=None,
                after={"status": batch.status},
            )
            removed += 1
    return removed
