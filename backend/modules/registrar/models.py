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
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisModality,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_TASK_TYPE_VALUES = _values(RegistrarTaskType)
_TASK_STATUS_VALUES = _values(RegistrarTaskStatus)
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
    thesis_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=False,
    )
    student_registrar_user_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    student_name: Mapped[str] = mapped_column(String(250), nullable=False)
    degree_codes: Mapped[str] = mapped_column(String(400), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    modality: Mapped[str] = mapped_column(String(16), nullable=False)
    credits: Mapped[int] = mapped_column(Integer, nullable=False)
    approver_name: Mapped[str] = mapped_column(String(250), nullable=False)
    confidentiality_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    academic_year_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=True,
    )
    external_reference: Mapped[str | None] = mapped_column(String(80), nullable=True)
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


class RegistrarEvent(Base):
    """One inbound registrar fact recorded by a clerk."""

    __tablename__ = "registrar_event"
    __table_args__ = (
        UniqueConstraint("task_id", name="uq_registrar_event_task_id"),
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
        Index("ix_registrar_event_thesis_id", "thesis_id"),
        Index("ix_registrar_event_status", "status"),
        Index("ix_registrar_event_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    task_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("registrar_task.id", ondelete="RESTRICT"),
        nullable=False,
    )
    thesis_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="RESTRICT"),
        nullable=False,
    )
    event_type: Mapped[str] = mapped_column(String(48), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    external_reference: Mapped[str] = mapped_column(String(80), nullable=False)
    academic_year_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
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
