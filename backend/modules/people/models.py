"""Persistence models for student, teacher, and external-person records."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.modules.people.names import short_person_name
from backend.platform.db import Base
from backend.shared.domain import RecordStatus
from backend.shared.ids import new_uuid7_str
from backend.shared.time import UTCDateTime, utc_now

if TYPE_CHECKING:
    from backend.modules.identity.models import User


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_STATUS_VALUES = _values(RecordStatus)


class Person(Base):
    """Canonical identity shared by accounts and people profiles."""

    __tablename__ = "person"
    __table_args__ = (
        UniqueConstraint("email", name="uq_person_email"),
        CheckConstraint("version >= 1", name="ck_person_version"),
        Index("ix_person_email", "email"),
        Index("ix_person_name", "last_name", "first_name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    id_card_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    account: Mapped[User | None] = relationship(
        "User",
        back_populates="person",
        uselist=False,
    )
    staff: Mapped[Staff | None] = relationship(
        "Staff",
        back_populates="person",
        uselist=False,
        lazy="joined",
    )
    student: Mapped[Student | None] = relationship(
        "Student",
        back_populates="person",
        uselist=False,
        lazy="joined",
    )
    teacher: Mapped[Teacher | None] = relationship(
        "Teacher",
        back_populates="person",
        uselist=False,
    )
    external_person: Mapped[ExternalPerson | None] = relationship(
        "ExternalPerson",
        back_populates="person",
        uselist=False,
    )

    __mapper_args__ = {"version_id_col": version}

    @property
    def display_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def short_name(self) -> str:
        """Compact table name; never stored or user-editable."""

        return short_person_name(self.first_name, self.last_name, self.display_name)

    def __repr__(self) -> str:
        return f"Person(id={self.id!r}, email={self.email!r})"


class Staff(Base):
    """An administrative-staff profile linked to one person."""

    __tablename__ = "staff"
    __table_args__ = (
        UniqueConstraint("person_id", name="uq_staff_person_id"),
        UniqueConstraint("employee_id", name="uq_staff_employee_id"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_staff_status"),
        CheckConstraint("version >= 1", name="ck_staff_version"),
        Index("ix_staff_person_id", "person_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    person_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("person.id", ondelete="RESTRICT"),
        nullable=False,
    )
    position: Mapped[str | None] = mapped_column(String(120), nullable=True)
    organisational_unit: Mapped[str | None] = mapped_column(String(160), nullable=True)
    employee_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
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

    person: Mapped[Person] = relationship("Person", back_populates="staff", lazy="joined")

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self) -> str:
        return f"Staff(person_id={self.person_id!r}, status={self.status!r})"


class Student(Base):
    """A student profile linked to one degree and one person."""

    __tablename__ = "student"
    __table_args__ = (
        UniqueConstraint("person_id", name="uq_student_person_id"),
        UniqueConstraint("registrar_user_id", name="uq_student_registrar_user_id"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_student_status"),
        CheckConstraint("version >= 1", name="ck_student_version"),
        Index("ix_student_degree_id", "degree_id"),
        Index("ix_student_person_id", "person_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    person_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("person.id", ondelete="RESTRICT"),
        nullable=False,
    )
    registrar_user_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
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

    person: Mapped[Person] = relationship(
        "Person",
        back_populates="student",
        lazy="selectin",
    )

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self) -> str:
        return f"Student(person_id={self.person_id!r}, degree_id={self.degree_id!r})"


class Teacher(Base):
    """A teaching-staff profile linked to one person."""

    __tablename__ = "teacher"
    __table_args__ = (
        UniqueConstraint("person_id", name="uq_teacher_person_id"),
        UniqueConstraint("employee_id", name="uq_teacher_employee_id"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_teacher_status"),
        CheckConstraint("version >= 1", name="ck_teacher_version"),
        Index("ix_teacher_full_time", "full_time"),
        Index("ix_teacher_person_id", "person_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    person_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("person.id", ondelete="RESTRICT"),
        nullable=False,
    )
    department: Mapped[str | None] = mapped_column(String(160), nullable=True)
    employee_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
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

    person: Mapped[Person] = relationship("Person", back_populates="teacher", lazy="joined")

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self) -> str:
        return f"Teacher(person_id={self.person_id!r}, full_time={self.full_time!r})"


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
    """An external advisor profile linked to an accountless person."""

    __tablename__ = "external_person"
    __table_args__ = (
        UniqueConstraint("person_id", name="uq_external_person_person_id"),
        CheckConstraint("status = 'ACTIVE'", name="ck_external_person_status"),
        CheckConstraint("version >= 1", name="ck_external_person_version"),
        Index("ix_external_person_person_id", "person_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    person_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("person.id", ondelete="RESTRICT"),
        nullable=False,
    )
    organisation: Mapped[str] = mapped_column(String(200), nullable=False)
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

    person: Mapped[Person] = relationship(
        "Person",
        back_populates="external_person",
        lazy="joined",
    )

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self) -> str:
        return f"ExternalPerson(person_id={self.person_id!r}, status={self.status!r})"
