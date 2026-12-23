"""Persistence models for student, teacher, and external-person records."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.modules.people.names import short_person_name
from backend.platform.db import Base
from backend.shared.domain import (
    RecordStatus,
    TeacherAvailabilityReason,
    TeacherAvailabilityStatus,
    TopicRequestAccessStatus,
)
from backend.shared.ids import new_uuid7_str
from backend.shared.text_limits import (
    ACCESS_REASON_MIN_CHARS,
    CODE_MAX_CHARS,
    EMAIL_MAX_CHARS,
    LINE_MAX_CHARS,
    PARAGRAPH_MAX_CHARS,
    REFERENCE_MAX_CHARS,
)
from backend.shared.time import UTCDateTime, utc_now

if TYPE_CHECKING:
    from backend.modules.identity.models import User


def _values(enum_type: type[StrEnum]) -> str:
    return ", ".join(f"'{value.value}'" for value in enum_type)


_STATUS_VALUES = _values(RecordStatus)
_TOPIC_REQUEST_ACCESS_VALUES = _values(TopicRequestAccessStatus)
_AVAILABILITY_REASON_VALUES = _values(TeacherAvailabilityReason)
_AVAILABILITY_STATUS_VALUES = _values(TeacherAvailabilityStatus)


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
    first_name: Mapped[str] = mapped_column(String(CODE_MAX_CHARS), nullable=False)
    last_name: Mapped[str] = mapped_column(String(CODE_MAX_CHARS), nullable=False)
    email: Mapped[str] = mapped_column(String(EMAIL_MAX_CHARS), nullable=False)
    id_card_number: Mapped[str | None] = mapped_column(String(CODE_MAX_CHARS), nullable=True)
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
    position: Mapped[str | None] = mapped_column(String(REFERENCE_MAX_CHARS), nullable=True)
    organisational_unit: Mapped[str | None] = mapped_column(
        String(REFERENCE_MAX_CHARS), nullable=True
    )
    employee_id: Mapped[str | None] = mapped_column(String(REFERENCE_MAX_CHARS), nullable=True)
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
    registrar_user_id: Mapped[str | None] = mapped_column(
        String(REFERENCE_MAX_CHARS), nullable=True
    )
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
    department: Mapped[str | None] = mapped_column(String(LINE_MAX_CHARS), nullable=True)
    employee_id: Mapped[str | None] = mapped_column(String(REFERENCE_MAX_CHARS), nullable=True)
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
        CheckConstraint(
            f"notes IS NULL OR length(notes) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_external_person_notes",
        ),
        CheckConstraint("version >= 1", name="ck_external_person_version"),
        Index("ix_external_person_person_id", "person_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    person_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("person.id", ondelete="RESTRICT"),
        nullable=False,
    )
    organisation: Mapped[str] = mapped_column(String(LINE_MAX_CHARS), nullable=False)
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


class StudentTopicRequestAccess(Base):
    """Clerk-controlled access to create new topic requests."""

    __tablename__ = "student_topic_request_access"
    __table_args__ = (
        UniqueConstraint("student_id", name="uq_student_topic_request_access_student"),
        CheckConstraint(
            f"status IN ({_TOPIC_REQUEST_ACCESS_VALUES})",
            name="ck_student_topic_request_access_status",
        ),
        CheckConstraint(
            f"length(trim(reason)) BETWEEN {ACCESS_REASON_MIN_CHARS} AND {PARAGRAPH_MAX_CHARS}",
            name="ck_student_topic_request_access_reason",
        ),
        CheckConstraint("version >= 1", name="ck_student_topic_request_access_version"),
        Index("ix_student_topic_request_access_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    student_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("student.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=TopicRequestAccessStatus.ALLOWED.value,
    )
    reason: Mapped[str] = mapped_column(
        Text(), nullable=False, default="Initial topic-request access."
    )
    effective_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
    )
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    updated_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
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
        return f"StudentTopicRequestAccess(student_id={self.student_id!r}, status={self.status!r})"


class TeacherAvailabilityExclusion(Base):
    """A teacher set aside for a term or a specific defence call."""

    __tablename__ = "teacher_availability_exclusion"
    __table_args__ = (
        CheckConstraint(
            f"reason_category IN ({_AVAILABILITY_REASON_VALUES})",
            name="ck_teacher_availability_reason",
        ),
        CheckConstraint(
            f"status IN ({_AVAILABILITY_STATUS_VALUES})",
            name="ck_teacher_availability_status",
        ),
        CheckConstraint(
            "capacity_factor >= 0 AND capacity_factor <= 1",
            name="ck_teacher_availability_capacity",
        ),
        CheckConstraint(
            f"private_note IS NULL OR length(private_note) <= {PARAGRAPH_MAX_CHARS}",
            name="ck_teacher_availability_private_note",
        ),
        CheckConstraint("version >= 1", name="ck_teacher_availability_version"),
        Index("ix_teacher_availability_teacher_id", "teacher_id"),
        Index("ix_teacher_availability_term_id", "term_id"),
        Index("ix_teacher_availability_call_id", "defence_call_id"),
        Index("ix_teacher_availability_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    teacher_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("teacher.id", ondelete="RESTRICT"),
        nullable=False,
    )
    term_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("term.id", ondelete="RESTRICT"),
        nullable=False,
    )
    defence_call_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("defence_call.id", ondelete="RESTRICT"),
        nullable=True,
    )
    reason_category: Mapped[str] = mapped_column(String(24), nullable=False)
    private_note: Mapped[str | None] = mapped_column(Text(), nullable=True)
    capacity_factor: Mapped[Decimal] = mapped_column(
        Numeric(3, 2),
        nullable=False,
        default=Decimal("1.00"),
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=TeacherAvailabilityStatus.ACTIVE.value,
    )
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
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
            "TeacherAvailabilityExclusion("
            f"teacher_id={self.teacher_id!r}, term_id={self.term_id!r}, "
            f"status={self.status!r})"
        )
