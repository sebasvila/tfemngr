"""Persistence models for thesis topics and confidentiality requests."""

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
    ConfidentialityReason,
    ConfidentialityStatus,
    ThesisModality,
    ThesisTopicStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import (
    CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS,
    LINE_MAX_CHARS,
    PAGE_MAX_CHARS,
    PARAGRAPH_MAX_CHARS,
)
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_STATUS_VALUES = _values(ThesisTopicStatus)
_MODALITY_VALUES = _values(ThesisModality)
_REASON_VALUES = _values(ConfidentialityReason)
_CONFIDENTIALITY_STATUS_VALUES = _values(ConfidentialityStatus)


class ThesisTopic(Base):
    """A durable topic owned by one teacher."""

    __tablename__ = "thesis_topic"
    __table_args__ = (
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_thesis_topic_status"),
        CheckConstraint(
            f"length(abstract) <= {PAGE_MAX_CHARS}",
            name="ck_thesis_topic_abstract",
        ),
        CheckConstraint(f"modality IN ({_MODALITY_VALUES})", name="ck_thesis_topic_modality"),
        CheckConstraint("version >= 1", name="ck_thesis_topic_version"),
        Index("ix_thesis_topic_owner_id", "owner_teacher_id"),
        Index("ix_thesis_topic_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    owner_teacher_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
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
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=ThesisTopicStatus.DRAFT.value,
    )
    last_interest_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}


class ThesisTopicDegree(Base):
    """A degree offered by a topic."""

    __tablename__ = "thesis_topic_degree"
    __table_args__ = (
        UniqueConstraint("topic_id", "degree_id", name="uq_thesis_topic_degree"),
        Index("ix_thesis_topic_degree_degree_id", "degree_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    topic_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_topic.id", ondelete="CASCADE"),
        nullable=False,
    )
    degree_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("degree.id", ondelete="RESTRICT"),
        nullable=False,
    )


class ThesisTopicCoadvisor(Base):
    """Optional single co-advisor for a modality A topic."""

    __tablename__ = "thesis_topic_coadvisor"
    __table_args__ = (
        UniqueConstraint("topic_id", name="uq_thesis_topic_coadvisor"),
        CheckConstraint(
            "(teacher_id IS NOT NULL AND external_person_id IS NULL) OR "
            "(teacher_id IS NULL AND external_person_id IS NOT NULL)",
            name="ck_thesis_topic_coadvisor_one_person",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    topic_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_topic.id", ondelete="CASCADE"),
        nullable=False,
    )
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


class ThesisTopicExternalAdvisor(Base):
    """External advisor attached to a modality B topic."""

    __tablename__ = "thesis_topic_external_advisor"
    __table_args__ = (UniqueConstraint("topic_id", name="uq_thesis_topic_external_advisor"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    topic_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_topic.id", ondelete="CASCADE"),
        nullable=False,
    )
    external_person_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("external_person.id", ondelete="RESTRICT"),
        nullable=False,
    )


class ConfidentialityRequest(Base):
    """Topic-level confidentiality request and vice-dean decision."""

    __tablename__ = "confidentiality_request"
    __table_args__ = (
        UniqueConstraint("topic_id", name="uq_confidentiality_request_topic"),
        CheckConstraint(
            f"status IN ({_CONFIDENTIALITY_STATUS_VALUES})",
            name="ck_confidentiality_request_status",
        ),
        CheckConstraint(
            f"reason IN ({_REASON_VALUES})",
            name="ck_confidentiality_request_reason",
        ),
        CheckConstraint(
            f"length(trim(justification)) >= {CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS} "
            f"AND length(justification) <= {PAGE_MAX_CHARS}",
            name="ck_confidentiality_request_justification",
        ),
        CheckConstraint(
            f"decision_note IS NULL OR length(decision_note) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_confidentiality_request_decision_note",
        ),
        CheckConstraint("window_months > 0", name="ck_confidentiality_request_window"),
        CheckConstraint("version >= 1", name="ck_confidentiality_request_version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    topic_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("thesis_topic.id", ondelete="CASCADE"),
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(String(40), nullable=False)
    justification: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=ConfidentialityStatus.PENDING.value,
    )
    requested_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    decided_by_user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    window_months: Mapped[int] = mapped_column(Integer, nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}
