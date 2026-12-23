"""Persistence models for the registrar task/event bridge."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.platform.db import Base
from backend.shared.domain import (
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarRejectionReason,
    RegistrarTaskItemStatus,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisModality,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import (
    CODE_MAX_CHARS,
    FILE_MAX_CHARS,
    LINE_MAX_CHARS,
    PAGE_MAX_CHARS,
    PARAGRAPH_MAX_CHARS,
    REFERENCE_MAX_CHARS,
)
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_TASK_TYPE_VALUES = _values(RegistrarTaskType)
_TASK_STATUS_VALUES = _values(RegistrarTaskStatus)
_ITEM_TYPE_VALUES = _values(RegistrarTaskItemType)
_ITEM_STATUS_VALUES = _values(RegistrarTaskItemStatus)
_BATCH_STATUS_VALUES = "'VALIDATED', 'APPLIED', 'FAILED', 'DISCARDED', 'REJECTED'"
_ROW_STATUS_VALUES = "'VALID', 'INVALID', 'APPLIED', 'NO_OP'"
_EVENT_TYPE_VALUES = _values(RegistrarEventType)
_EVENT_STATUS_VALUES = _values(RegistrarEventStatus)
_REJECTION_REASON_VALUES = _values(RegistrarRejectionReason)
_MODALITY_VALUES = _values(ThesisModality)


class RegistrarTask(Base):
    """Durable outbound work for a clerk to reflect at the registrar."""

    __tablename__ = "registrar_task"
    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_registrar_task_dedupe_key"),
        CheckConstraint(
            f"task_type IN ({_TASK_TYPE_VALUES})",
            name="ck_registrar_task_type",
        ),
        CheckConstraint(
            f"status IN ({_TASK_STATUS_VALUES})",
            name="ck_registrar_task_status",
        ),
        CheckConstraint(
            f"modality IN ({_MODALITY_VALUES})",
            name="ck_registrar_task_modality",
        ),
        CheckConstraint(
            f"rejection_reason IS NULL OR rejection_reason IN ({_REJECTION_REASON_VALUES})",
            name="ck_registrar_task_rejection_reason",
        ),
        CheckConstraint("credits > 0", name="ck_registrar_task_credits"),
        CheckConstraint(
            "task_type <> 'THESIS_INSCRIPTION' OR ("
            "thesis_id IS NOT NULL AND student_name IS NOT NULL "
            "AND degree_code IS NOT NULL AND title IS NOT NULL "
            "AND modality IS NOT NULL AND credits IS NOT NULL "
            "AND approver_name IS NOT NULL)",
            name="ck_registrar_task_inscription_fields",
        ),
        CheckConstraint(
            f"notes IS NULL OR length(notes) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_registrar_task_notes",
        ),
        CheckConstraint("version >= 1", name="ck_registrar_task_version"),
        Index("ix_registrar_task_status", "status"),
        Index("ix_registrar_task_thesis_id", "thesis_id"),
        Index("ix_registrar_task_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    task_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=RegistrarTaskStatus.PENDING.value,
    )
    thesis_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=True,
    )
    student_registrar_user_id: Mapped[str | None] = mapped_column(
        String(REFERENCE_MAX_CHARS), nullable=True
    )
    student_name: Mapped[str | None] = mapped_column(String(LINE_MAX_CHARS), nullable=True)
    degree_code: Mapped[str | None] = mapped_column(String(CODE_MAX_CHARS), nullable=True)
    title: Mapped[str | None] = mapped_column(String(LINE_MAX_CHARS), nullable=True)
    modality: Mapped[str | None] = mapped_column(String(16), nullable=True)
    credits: Mapped[int | None] = mapped_column(Integer, nullable=True)
    approver_name: Mapped[str | None] = mapped_column(String(LINE_MAX_CHARS), nullable=True)
    confidentiality_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    academic_year_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=True,
    )
    external_reference: Mapped[str | None] = mapped_column(
        String(REFERENCE_MAX_CHARS), nullable=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(200), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}


class RegistrarTaskItem(Base):
    """One typed row of bulk registrar work below a task header."""

    __tablename__ = "registrar_task_item"
    __table_args__ = (
        UniqueConstraint(
            "task_id",
            "external_reference",
            name="uq_registrar_task_item_external_reference",
        ),
        CheckConstraint(
            f"item_type IN ({_ITEM_TYPE_VALUES})",
            name="ck_registrar_task_item_type",
        ),
        CheckConstraint(
            f"status IN ({_ITEM_STATUS_VALUES})",
            name="ck_registrar_task_item_status",
        ),
        CheckConstraint(
            f"error_message IS NULL OR length(error_message) <= {PAGE_MAX_CHARS}",
            name="ck_registrar_task_item_error_message",
        ),
        CheckConstraint("version >= 1", name="ck_registrar_task_item_version"),
        Index("ix_registrar_task_item_task_id", "task_id"),
        Index("ix_registrar_task_item_status", "status"),
        Index("ix_registrar_task_item_type", "item_type"),
        Index("ix_registrar_task_item_external_reference", "external_reference"),
        Index("ix_registrar_task_item_thesis_id", "thesis_id"),
        Index("ix_registrar_task_item_student_id", "student_id"),
        Index("ix_registrar_task_item_teacher_id", "teacher_id"),
        Index("ix_registrar_task_item_person_id", "person_id"),
        Index("ix_registrar_task_item_term_id", "term_id"),
        Index("ix_registrar_task_item_call_id", "call_id"),
        Index("ix_registrar_task_item_csv_row_id", "csv_row_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    task_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("registrar_task.id", ondelete="CASCADE"),
        nullable=False,
    )
    item_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=RegistrarTaskItemStatus.PENDING.value,
    )
    external_reference: Mapped[str] = mapped_column(String(LINE_MAX_CHARS), nullable=False)
    csv_row_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("csv_import_row.id", ondelete="SET NULL"),
        nullable=True,
    )
    event_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    thesis_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=True,
    )
    student_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=True,
    )
    teacher_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
        nullable=True,
    )
    person_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("person.id", ondelete="RESTRICT"),
        nullable=True,
    )
    term_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("term.id", ondelete="RESTRICT"),
        nullable=True,
    )
    call_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("defence_call.id", ondelete="RESTRICT"),
        nullable=True,
    )
    error_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text(), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self) -> str:
        return (
            f"RegistrarTaskItem(item_type={self.item_type!r}, "
            f"status={self.status!r}, external_reference={self.external_reference!r})"
        )


class RegistrarEvent(Base):
    """One inbound registrar fact recorded by a clerk."""

    __tablename__ = "registrar_event"
    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_registrar_event_dedupe_key"),
        CheckConstraint(
            f"event_type IN ({_EVENT_TYPE_VALUES})",
            name="ck_registrar_event_type",
        ),
        CheckConstraint(
            f"status IN ({_EVENT_STATUS_VALUES})",
            name="ck_registrar_event_status",
        ),
        CheckConstraint(
            f"rejection_reason IS NULL OR rejection_reason IN ({_REJECTION_REASON_VALUES})",
            name="ck_registrar_event_rejection_reason",
        ),
        CheckConstraint(
            f"notes IS NULL OR length(notes) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_registrar_event_notes",
        ),
        Index("ix_registrar_event_task_id", "task_id"),
        Index("ix_registrar_event_item_id", "item_id"),
        Index("ix_registrar_event_thesis_id", "thesis_id"),
        Index("ix_registrar_event_student_id", "student_id"),
        Index("ix_registrar_event_teacher_id", "teacher_id"),
        Index("ix_registrar_event_person_id", "person_id"),
        Index("ix_registrar_event_status", "status"),
        Index("ix_registrar_event_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    task_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("registrar_task.id", ondelete="RESTRICT"),
        nullable=True,
    )
    item_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("registrar_task_item.id", ondelete="RESTRICT"),
        nullable=True,
    )
    thesis_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=True,
    )
    student_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=True,
    )
    teacher_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
        nullable=True,
    )
    person_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("person.id", ondelete="RESTRICT"),
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(String(48), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    external_reference: Mapped[str] = mapped_column(String(REFERENCE_MAX_CHARS), nullable=False)
    academic_year_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=True,
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(200), nullable=False)
    created_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    applied_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    def __repr__(self) -> str:
        return f"RegistrarEvent(event_type={self.event_type!r}, status={self.status!r})"


class CsvImportBatch(Base):
    """A validated or rejected registrar CSV upload."""

    __tablename__ = "csv_import_batch"
    __table_args__ = (
        UniqueConstraint(
            "template_id",
            "checksum",
            name="uq_csv_import_batch_template_checksum",
        ),
        CheckConstraint(
            f"status IN ({_BATCH_STATUS_VALUES})",
            name="ck_csv_import_batch_status",
        ),
        CheckConstraint("file_size >= 0", name="ck_csv_import_batch_file_size"),
        CheckConstraint(
            f"error_message IS NULL OR length(error_message) <= {PAGE_MAX_CHARS}",
            name="ck_csv_import_batch_error_message",
        ),
        CheckConstraint("version >= 1", name="ck_csv_import_batch_version"),
        Index("ix_csv_import_batch_template_id", "template_id"),
        Index("ix_csv_import_batch_status", "status"),
        Index("ix_csv_import_batch_checksum", "checksum"),
        Index("ix_csv_import_batch_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    template_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="VALIDATED")
    file_name: Mapped[str] = mapped_column(String(FILE_MAX_CHARS), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    valid_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invalid_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applied_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    uploaded_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    task_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("registrar_task.id", ondelete="SET NULL"),
        nullable=True,
    )
    raw_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
    applied_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self) -> str:
        return (
            f"CsvImportBatch(template_id={self.template_id!r}, "
            f"status={self.status!r}, checksum={self.checksum!r})"
        )


class CsvImportRow(Base):
    """One parsed row and its validation or apply outcome."""

    __tablename__ = "csv_import_row"
    __table_args__ = (
        UniqueConstraint("batch_id", "row_number", name="uq_csv_import_row_number"),
        CheckConstraint(
            f"status IN ({_ROW_STATUS_VALUES})",
            name="ck_csv_import_row_status",
        ),
        CheckConstraint(
            f"error_message IS NULL OR length(error_message) <= {PAGE_MAX_CHARS}",
            name="ck_csv_import_row_error_message",
        ),
        Index("ix_csv_import_row_batch_id", "batch_id"),
        Index("ix_csv_import_row_status", "status"),
        Index("ix_csv_import_row_external_reference", "external_reference"),
        Index("ix_csv_import_row_thesis_id", "thesis_id"),
        Index("ix_csv_import_row_student_id", "student_id"),
        Index("ix_csv_import_row_teacher_id", "teacher_id"),
        Index("ix_csv_import_row_person_id", "person_id"),
        Index("ix_csv_import_row_term_id", "term_id"),
        Index("ix_csv_import_row_call_id", "call_id"),
        Index("ix_csv_import_row_task_id", "task_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    batch_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("csv_import_batch.id", ondelete="CASCADE"),
        nullable=False,
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    external_reference: Mapped[str | None] = mapped_column(
        String(REFERENCE_MAX_CHARS), nullable=True
    )
    task_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("registrar_task.id", ondelete="SET NULL"),
        nullable=True,
    )
    payload_json: Mapped[str] = mapped_column(Text(), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="VALID")
    error_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    error_field: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text(), nullable=True)
    thesis_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=True,
    )
    student_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=True,
    )
    teacher_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
        nullable=True,
    )
    person_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("person.id", ondelete="RESTRICT"),
        nullable=True,
    )
    term_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("term.id", ondelete="RESTRICT"),
        nullable=True,
    )
    call_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("defence_call.id", ondelete="RESTRICT"),
        nullable=True,
    )
    event_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    def __repr__(self) -> str:
        return (
            f"CsvImportRow(batch_id={self.batch_id!r}, "
            f"row_number={self.row_number!r}, status={self.status!r})"
        )
