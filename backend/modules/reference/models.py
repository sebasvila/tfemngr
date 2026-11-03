"""Persistence models for academic reference data."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.platform.db import Base
from backend.shared.domain import DefenceCallKind, DegreeKind, DegreeLevel, RecordStatus
from backend.shared.ids import new_uuid7_str
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_STATUS_VALUES = _values(RecordStatus)
_LEVEL_VALUES = _values(DegreeLevel)
_DEGREE_KIND_VALUES = _values(DegreeKind)
_CALL_KIND_VALUES = _values(DefenceCallKind)


class AcademicYear(Base):
    """Container for terms and policy versions."""

    __tablename__ = "academic_year"
    __table_args__ = (
        UniqueConstraint("code", name="uq_academic_year_code"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_academic_year_status"),
        CheckConstraint("starts_on < ends_on", name="ck_academic_year_dates"),
        CheckConstraint("version >= 1", name="ck_academic_year_version"),
        Index("ix_academic_year_dates", "starts_on", "ends_on"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    starts_on: Mapped[date] = mapped_column(Date(), nullable=False)
    ends_on: Mapped[date] = mapped_column(Date(), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=RecordStatus.ACTIVE.value,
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

    def __repr__(self) -> str:
        return f"AcademicYear(code={self.code!r}, status={self.status!r})"


class Term(Base):
    """An academic period with inscription and enrolment windows."""

    __tablename__ = "term"
    __table_args__ = (
        UniqueConstraint("academic_year_id", "code", name="uq_term_year_code"),
        UniqueConstraint("academic_year_id", "sequence", name="uq_term_year_sequence"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_term_status"),
        CheckConstraint("sequence >= 1", name="ck_term_sequence"),
        CheckConstraint("starts_on < ends_on", name="ck_term_dates"),
        CheckConstraint(
            "enrolment_opens_at < enrolment_closes_at",
            name="ck_term_enrolment_window",
        ),
        CheckConstraint("version >= 1", name="ck_term_version"),
        Index("ix_term_academic_year_id", "academic_year_id"),
        Index("ix_term_dates", "starts_on", "ends_on"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    academic_year_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    starts_on: Mapped[date] = mapped_column(Date(), nullable=False)
    ends_on: Mapped[date] = mapped_column(Date(), nullable=False)
    inscription_deadline: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    enrolment_opens_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    enrolment_closes_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=RecordStatus.ACTIVE.value,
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

    def __repr__(self) -> str:
        return f"Term(code={self.code!r}, academic_year_id={self.academic_year_id!r})"


class Degree(Base):
    """A study programme at the undergraduate or master level."""

    __tablename__ = "degree"
    __table_args__ = (
        UniqueConstraint("code", name="uq_degree_code"),
        CheckConstraint(f"level IN ({_LEVEL_VALUES})", name="ck_degree_level"),
        CheckConstraint(f"kind IN ({_DEGREE_KIND_VALUES})", name="ck_degree_kind"),
        CheckConstraint(
            "tfe_credits IS NULL OR tfe_credits > 0",
            name="ck_degree_tfe_credits",
        ),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_degree_status"),
        CheckConstraint("version >= 1", name="ck_degree_version"),
        Index("ix_degree_level", "level"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    level: Mapped[str] = mapped_column(String(24), nullable=False)
    kind: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=DegreeKind.SINGLE.value,
    )
    tfe_credits: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=RecordStatus.ACTIVE.value,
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

    def __repr__(self) -> str:
        return (
            f"Degree(code={self.code!r}, level={self.level!r}, "
            f"kind={self.kind!r}, tfe_credits={self.tfe_credits!r})"
        )


class DoubleDegreeBase(Base):
    """An immutable base-degree link for a first-class double degree."""

    __tablename__ = "double_degree_base"
    __table_args__ = (
        UniqueConstraint(
            "double_degree_id",
            "base_degree_id",
            name="uq_double_degree_base_pair",
        ),
        UniqueConstraint(
            "double_degree_id",
            "position",
            name="uq_double_degree_base_position",
        ),
        CheckConstraint("position IN (1, 2)", name="ck_double_degree_base_position"),
        CheckConstraint(
            "double_degree_id <> base_degree_id",
            name="ck_double_degree_base_distinct",
        ),
        Index("ix_double_degree_base_base_degree_id", "base_degree_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    double_degree_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("degree.id", ondelete="RESTRICT"),
        nullable=False,
    )
    base_degree_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("degree.id", ondelete="RESTRICT"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class KnowledgeArea(Base):
    """An area of knowledge used by teachers and topics."""

    __tablename__ = "knowledge_area"
    __table_args__ = (
        UniqueConstraint("code", name="uq_knowledge_area_code"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_knowledge_area_status"),
        CheckConstraint("version >= 1", name="ck_knowledge_area_version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text(), nullable=True)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=RecordStatus.ACTIVE.value,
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

    def __repr__(self) -> str:
        return f"KnowledgeArea(code={self.code!r}, status={self.status!r})"


class DefenceCall(Base):
    """A defence call inside a term; scheduling is added in Phase 2."""

    __tablename__ = "defence_call"
    __table_args__ = (
        UniqueConstraint("term_id", "code", name="uq_defence_call_term_code"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_defence_call_status"),
        CheckConstraint(f"kind IN ({_CALL_KIND_VALUES})", name="ck_defence_call_kind"),
        CheckConstraint(
            "defence_starts_on <= defence_ends_on",
            name="ck_defence_call_dates",
        ),
        CheckConstraint("version >= 1", name="ck_defence_call_version"),
        Index("ix_defence_call_term_id", "term_id"),
        Index("ix_defence_call_deadline", "submission_deadline"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    term_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("term.id", ondelete="RESTRICT"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    submission_deadline: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    defence_starts_on: Mapped[date] = mapped_column(Date(), nullable=False)
    defence_ends_on: Mapped[date] = mapped_column(Date(), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=RecordStatus.ACTIVE.value,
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

    def __repr__(self) -> str:
        return f"DefenceCall(code={self.code!r}, term_id={self.term_id!r})"
