"""Persistence models for topic requests, theses, and agreements."""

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
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.platform.db import Base
from backend.shared.domain import (
    ThesisDegreeKind,
    ThesisModality,
    ThesisStatus,
    ThesisSupervisorRole,
    TopicRequestClosedReason,
    TopicRequestStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import LINE_MAX_CHARS, PAGE_MAX_CHARS, REFERENCE_MAX_CHARS
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_REQUEST_STATUS_VALUES = _values(TopicRequestStatus)
_CLOSED_REASON_VALUES = _values(TopicRequestClosedReason)
_THESIS_STATUS_VALUES = _values(ThesisStatus)
_SUPERVISOR_ROLE_VALUES = _values(ThesisSupervisorRole)
_THESIS_DEGREE_KIND_VALUES = _values(ThesisDegreeKind)
_MODALITY_VALUES = _values(ThesisModality)


class TopicRequest(Base):
    """A student's request for one offered degree of a topic."""

    __tablename__ = "topic_request"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({_REQUEST_STATUS_VALUES})",
            name="ck_topic_request_status",
        ),
        CheckConstraint(
            f"closed_reason IS NULL OR closed_reason IN ({_CLOSED_REASON_VALUES})",
            name="ck_topic_request_closed_reason",
        ),
        CheckConstraint("version >= 1", name="ck_topic_request_version"),
        UniqueConstraint("topic_id", "student_id", name="uq_topic_request_student_topic"),
        Index("ix_topic_request_topic_id", "topic_id"),
        Index("ix_topic_request_student_id", "student_id"),
        Index(
            "uq_topic_request_student_pending",
            "student_id",
            unique=True,
            sqlite_where=text("status = 'PENDING'"),
            postgresql_where=text("status = 'PENDING'"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    topic_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_topic.id", ondelete="RESTRICT"),
        nullable=False,
    )
    student_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
    )
    degree_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("degree.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=TopicRequestStatus.PENDING.value,
    )
    closed_reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}


class Thesis(Base):
    """A durable thesis created from an accepted topic request."""

    __tablename__ = "thesis"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({_THESIS_STATUS_VALUES})",
            name="ck_thesis_status",
        ),
        CheckConstraint(
            f"length(abstract) <= {PAGE_MAX_CHARS}",
            name="ck_thesis_abstract",
        ),
        CheckConstraint(f"modality IN ({_MODALITY_VALUES})", name="ck_thesis_modality"),
        CheckConstraint("credits > 0", name="ck_thesis_credits"),
        CheckConstraint("version >= 1", name="ck_thesis_version"),
        Index("ix_thesis_student_id", "student_id"),
        Index("ix_thesis_source_topic_id", "source_topic_id"),
        Index("ix_thesis_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    student_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source_topic_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_topic.id", ondelete="RESTRICT"),
        nullable=False,
    )
    degree_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("degree.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(LINE_MAX_CHARS), nullable=False)
    abstract: Mapped[str] = mapped_column(Text, nullable=False)
    modality: Mapped[str] = mapped_column(String(16), nullable=False)
    main_area_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("knowledge_area.id", ondelete="RESTRICT"),
        nullable=False,
    )
    secondary_area_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("knowledge_area.id", ondelete="RESTRICT"),
        nullable=True,
    )
    credits: Mapped[int] = mapped_column(Integer, nullable=False)
    registrar_reference: Mapped[str | None] = mapped_column(
        String(REFERENCE_MAX_CHARS), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=ThesisStatus.DRAFT.value,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}


class ThesisDegree(Base):
    """Snapshot of the primary degree and DDST base degrees."""

    __tablename__ = "thesis_degree"
    __table_args__ = (
        CheckConstraint(
            f"kind IN ({_THESIS_DEGREE_KIND_VALUES})",
            name="ck_thesis_degree_kind",
        ),
        UniqueConstraint("thesis_id", "degree_id", "kind", name="uq_thesis_degree"),
        Index("ix_thesis_degree_thesis_id", "thesis_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    thesis_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="CASCADE"),
        nullable=False,
    )
    degree_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("degree.id", ondelete="RESTRICT"),
        nullable=False,
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(LINE_MAX_CHARS), nullable=False)
    level: Mapped[str] = mapped_column(String(24), nullable=False)
    tfe_credits: Mapped[int] = mapped_column(Integer, nullable=False)


class ThesisSupervisor(Base):
    """Snapshot of an advisor, co-advisor, or tutor relationship."""

    __tablename__ = "thesis_supervisor"
    __table_args__ = (
        CheckConstraint(
            f"role IN ({_SUPERVISOR_ROLE_VALUES})",
            name="ck_thesis_supervisor_role",
        ),
        CheckConstraint(
            "(teacher_id IS NOT NULL AND external_person_id IS NULL) OR "
            "(teacher_id IS NULL AND external_person_id IS NOT NULL)",
            name="ck_thesis_supervisor_one_person",
        ),
        UniqueConstraint("thesis_id", "role", name="uq_thesis_supervisor_role"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    thesis_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    teacher_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
        nullable=True,
    )
    external_person_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("external_person.id", ondelete="RESTRICT"),
        nullable=True,
    )


class ThesisAgreement(Base):
    """Pending authenticated acceptance of a thesis."""

    __tablename__ = "thesis_agreement"
    __table_args__ = (
        UniqueConstraint("thesis_id", name="uq_thesis_agreement_thesis"),
        CheckConstraint("version >= 1", name="ck_thesis_agreement_version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    thesis_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis.id", ondelete="CASCADE"),
        nullable=False,
    )
    student_accepted_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    approver_accepted_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    student_accepted_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    approver_accepted_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    student_accepted_thesis_version: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    approver_accepted_thesis_version: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}
