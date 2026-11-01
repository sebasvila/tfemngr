"""API models for students, teachers, and external persons."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, model_validator

from backend.shared.domain import RecordStatus


class TeacherCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=150)
    email: EmailStr
    id_card_number: str | None = Field(default=None, max_length=40)
    department: str | None = Field(default=None, max_length=160)
    employee_id: str | None = Field(default=None, max_length=80)
    full_time: bool = True
    area_ids: list[str] = Field(default_factory=list, max_length=50)
    degree_ids: list[str] = Field(default_factory=list, max_length=50)
    user_id: str | None = Field(default=None, max_length=36)
    status: RecordStatus = RecordStatus.ACTIVE


class TeacherUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=150)
    email: EmailStr | None = None
    id_card_number: str | None = Field(default=None, max_length=40)
    department: str | None = Field(default=None, max_length=160)
    employee_id: str | None = Field(default=None, max_length=80)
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
    email: EmailStr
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
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=150)
    email: EmailStr
    id_card_number: str | None = Field(default=None, max_length=40)
    registrar_user_id: str | None = Field(default=None, min_length=1, max_length=80)
    degree_id: str = Field(min_length=1, max_length=36)
    user_id: str | None = Field(default=None, max_length=36)
    status: RecordStatus = RecordStatus.ACTIVE


class StudentUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=150)
    email: EmailStr | None = None
    id_card_number: str | None = Field(default=None, max_length=40)
    registrar_user_id: str | None = Field(default=None, min_length=1, max_length=80)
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
    email: EmailStr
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
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=150)
    email: EmailStr
    id_card_number: str | None = Field(default=None, max_length=40)
    organisation: str = Field(min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    status: RecordStatus = RecordStatus.ACTIVE


class ExternalPersonUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=150)
    email: EmailStr | None = None
    id_card_number: str | None = Field(default=None, max_length=40)
    organisation: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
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
    email: EmailStr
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
