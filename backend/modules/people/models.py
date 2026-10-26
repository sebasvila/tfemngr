"""Persistence models for student, teacher, and external-person records."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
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
from backend.shared.domain import RecordStatus
from backend.shared.ids import new_uuid7_str
from backend.shared.time import UTCDateTime, utc_now


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_STATUS_VALUES = _values(RecordStatus)


class Student(Base):
    """A student profile linked to one degree."""

    __tablename__ = "student"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_student_user_id"),
        UniqueConstraint("email", name="uq_student_email"),
        UniqueConstraint("id_card_number", name="uq_student_id_card_number"),
        UniqueConstraint("registrar_reference", name="uq_student_registrar_reference"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_student_status"),
        CheckConstraint("version >= 1", name="ck_student_version"),
        Index("ix_student_degree_id", "degree_id"),
        Index("ix_student_name", "last_name", "first_name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    id_card_number: Mapped[str] = mapped_column(String(40), nullable=False)
    registrar_reference: Mapped[str] = mapped_column(String(80), nullable=False)
    degree_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("degree.id", ondelete="RESTRICT"),
        nullable=False,
    )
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
        return f"Student(email={self.email!r}, degree_id={self.degree_id!r})"


class Teacher(Base):
    """A teaching-staff profile."""

    __tablename__ = "teacher"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_teacher_user_id"),
        UniqueConstraint("email", name="uq_teacher_email"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_teacher_status"),
        CheckConstraint("version >= 1", name="ck_teacher_version"),
        Index("ix_teacher_name", "last_name", "first_name"),
        Index("ix_teacher_full_time", "full_time"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    full_time: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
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
        return f"Teacher(email={self.email!r}, full_time={self.full_time!r})"


class TeacherArea(Base):
    """A knowledge area taught by a teacher."""

    __tablename__ = "teacher_area"
    __table_args__ = (
        UniqueConstraint("teacher_id", "area_id", name="uq_teacher_area"),
        Index("ix_teacher_area_area_id", "area_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    teacher_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="CASCADE"),
        nullable=False,
    )
    area_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("knowledge_area.id", ondelete="RESTRICT"),
        nullable=False,
    )


class TeacherDegree(Base):
    """A degree taught by a teacher."""

    __tablename__ = "teacher_degree"
    __table_args__ = (
        UniqueConstraint("teacher_id", "degree_id", name="uq_teacher_degree"),
        Index("ix_teacher_degree_degree_id", "degree_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    teacher_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="CASCADE"),
        nullable=False,
    )
    degree_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("degree.id", ondelete="RESTRICT"),
        nullable=False,
    )


class ExternalPerson(Base):
    """An external advisor who never receives an account."""

    __tablename__ = "external_person"
    __table_args__ = (
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_external_person_status"),
        CheckConstraint("version >= 1", name="ck_external_person_version"),
        Index("ix_external_person_name", "last_name", "first_name"),
        Index("ix_external_person_email", "email"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    organisation: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text(), nullable=True)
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
        return f"ExternalPerson(email={self.email!r}, status={self.status!r})"
