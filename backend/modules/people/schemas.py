"""API models for students, teachers, and external persons."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field, model_validator

from backend.shared.domain import (
    RecordStatus,
    TeacherAvailabilityReason,
    TeacherAvailabilityStatus,
    TopicRequestAccessStatus,
)
from backend.shared.text_limits import (
    ACCESS_REASON_MIN_CHARS,
    CODE_MAX_CHARS,
    EMAIL_MAX_CHARS,
    LINE_MAX_CHARS,
    PARAGRAPH_MAX_CHARS,
    REFERENCE_MAX_CHARS,
)


class TeacherCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr = Field(max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)
    department: str | None = Field(default=None, max_length=LINE_MAX_CHARS)
    employee_id: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    full_time: bool = True
    area_ids: list[str] = Field(default_factory=list, max_length=50)
    degree_ids: list[str] = Field(default_factory=list, max_length=50)
    user_id: str | None = Field(default=None, max_length=36)
    status: RecordStatus = RecordStatus.ACTIVE


class TeacherUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr | None = Field(default=None, max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)
    department: str | None = Field(default=None, max_length=LINE_MAX_CHARS)
    employee_id: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    full_time: bool | None = None
    area_ids: list[str] | None = Field(default=None, max_length=50)
    degree_ids: list[str] | None = Field(default=None, max_length=50)
    user_id: str | None = Field(default=None, max_length=36)
    status: RecordStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> TeacherUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class TeacherRead(BaseModel):
    id: str
    person_id: str
    user_id: str | None
    first_name: str
    last_name: str
    email: EmailStr = Field(max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None
    department: str | None
    employee_id: str | None
    full_time: bool
    area_ids: list[str]
    degree_ids: list[str]
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class TeacherList(BaseModel):
    items: list[TeacherRead]
    total: int
    limit: int
    offset: int


class StudentCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr = Field(max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)
    registrar_user_id: str | None = Field(
        default=None, min_length=1, max_length=REFERENCE_MAX_CHARS
    )
    degree_id: str = Field(min_length=1, max_length=36)
    user_id: str | None = Field(default=None, max_length=36)
    status: RecordStatus = RecordStatus.ACTIVE


class StudentUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr | None = Field(default=None, max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)
    registrar_user_id: str | None = Field(
        default=None, min_length=1, max_length=REFERENCE_MAX_CHARS
    )
    degree_id: str | None = Field(default=None, min_length=1, max_length=36)
    user_id: str | None = Field(default=None, max_length=36)
    status: RecordStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> StudentUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class StudentRead(BaseModel):
    id: str
    person_id: str
    user_id: str | None
    first_name: str
    last_name: str
    email: EmailStr = Field(max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None
    registrar_user_id: str | None
    degree_id: str
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class StudentList(BaseModel):
    items: list[StudentRead]
    total: int
    limit: int
    offset: int


class ExternalPersonCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr = Field(max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)
    organisation: str = Field(min_length=1, max_length=LINE_MAX_CHARS)
    notes: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    status: RecordStatus = RecordStatus.ACTIVE


class ExternalPersonUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr | None = Field(default=None, max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)
    organisation: str | None = Field(default=None, max_length=LINE_MAX_CHARS)
    notes: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    status: RecordStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> ExternalPersonUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class ExternalPersonRead(BaseModel):
    id: str
    person_id: str
    first_name: str
    last_name: str
    email: EmailStr = Field(max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None
    organisation: str
    notes: str | None
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class ExternalPersonList(BaseModel):
    items: list[ExternalPersonRead]
    total: int
    limit: int
    offset: int


class StudentTopicRequestAccessHistoryRead(BaseModel):
    status: TopicRequestAccessStatus
    reason: str
    changed_at: datetime
    changed_by_name: str | None


class StudentTopicRequestAccessRead(BaseModel):
    student_id: str
    status: TopicRequestAccessStatus
    reason: str
    effective_at: datetime
    created_by: str | None
    updated_by: str | None
    updated_by_name: str | None = None
    version: int
    created_at: datetime
    updated_at: datetime
    history: list[StudentTopicRequestAccessHistoryRead] = Field(default_factory=list)


class StudentTopicRequestAccessUpdate(BaseModel):
    status: TopicRequestAccessStatus
    reason: str = Field(min_length=ACCESS_REASON_MIN_CHARS, max_length=PARAGRAPH_MAX_CHARS)
    version: int = Field(ge=1)


class TeacherAvailabilityExclusionCreate(BaseModel):
    teacher_id: str = Field(min_length=1, max_length=36)
    term_id: str = Field(min_length=1, max_length=36)
    defence_call_id: str | None = Field(default=None, max_length=36)
    reason_category: TeacherAvailabilityReason
    private_note: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    capacity_factor: Decimal | None = Field(
        default=None,
        ge=0,
        le=1,
        max_digits=3,
        decimal_places=2,
    )


class TeacherAvailabilityExclusionUpdate(BaseModel):
    reason_category: TeacherAvailabilityReason | None = None
    private_note: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    capacity_factor: Decimal | None = Field(
        default=None,
        ge=0,
        le=1,
        max_digits=3,
        decimal_places=2,
    )
    status: TeacherAvailabilityStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> TeacherAvailabilityExclusionUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class TeacherAvailabilityExclusionRead(BaseModel):
    id: str
    teacher_id: str
    teacher_first_name: str
    teacher_last_name: str
    term_id: str
    term_code: str
    defence_call_id: str | None
    defence_call_code: str | None
    reason_category: TeacherAvailabilityReason
    private_note: str | None
    capacity_factor: Decimal
    status: TeacherAvailabilityStatus
    created_by: str | None
    approved_by: str | None
    version: int
    created_at: datetime
    updated_at: datetime


class TeacherAvailabilityExclusionList(BaseModel):
    items: list[TeacherAvailabilityExclusionRead]
    total: int
    limit: int
    offset: int
