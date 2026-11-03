"""API models for academic reference data."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator

from backend.shared.domain import DefenceCallKind, DegreeKind, DegreeLevel, RecordStatus

CODE_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$"


class AcademicYearCreate(BaseModel):
    code: str = Field(min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=200)
    starts_on: date
    ends_on: date
    status: RecordStatus = RecordStatus.ACTIVE


class AcademicYearUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    starts_on: date | None = None
    ends_on: date | None = None
    status: RecordStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> AcademicYearUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class AcademicYearRead(BaseModel):
    id: str
    code: str
    name: str
    starts_on: date
    ends_on: date
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class AcademicYearList(BaseModel):
    items: list[AcademicYearRead]
    total: int
    limit: int
    offset: int


class TermCreate(BaseModel):
    academic_year_id: str = Field(min_length=1, max_length=36)
    code: str = Field(min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=200)
    sequence: int = Field(ge=1, le=12)
    starts_on: date
    ends_on: date
    inscription_deadline: datetime
    enrolment_opens_at: datetime
    enrolment_closes_at: datetime
    status: RecordStatus = RecordStatus.ACTIVE


class TermUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    sequence: int | None = Field(default=None, ge=1, le=12)
    starts_on: date | None = None
    ends_on: date | None = None
    inscription_deadline: datetime | None = None
    enrolment_opens_at: datetime | None = None
    enrolment_closes_at: datetime | None = None
    status: RecordStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> TermUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class TermRead(BaseModel):
    id: str
    academic_year_id: str
    code: str
    name: str
    sequence: int
    starts_on: date
    ends_on: date
    inscription_deadline: datetime
    enrolment_opens_at: datetime
    enrolment_closes_at: datetime
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class TermList(BaseModel):
    items: list[TermRead]
    total: int
    limit: int
    offset: int


class DegreeCreate(BaseModel):
    code: str = Field(min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=200)
    level: DegreeLevel
    kind: DegreeKind = DegreeKind.SINGLE
    tfe_credits: int | None = Field(default=None, ge=1, le=999)
    base_degree_ids: list[str] = Field(default_factory=list, max_length=2)
    status: RecordStatus = RecordStatus.ACTIVE


class DegreeUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    level: DegreeLevel | None = None
    tfe_credits: int | None = Field(default=None, ge=1, le=999)
    status: RecordStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> DegreeUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class DegreeBaseRead(BaseModel):
    id: str
    code: str
    name: str
    level: DegreeLevel
    tfe_credits: int | None


class DegreeRead(BaseModel):
    id: str
    code: str
    name: str
    level: DegreeLevel
    kind: DegreeKind
    tfe_credits: int | None
    base_degrees: list[DegreeBaseRead]
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class DegreeList(BaseModel):
    items: list[DegreeRead]
    total: int
    limit: int
    offset: int


class KnowledgeAreaCreate(BaseModel):
    code: str = Field(min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: RecordStatus = RecordStatus.ACTIVE


class KnowledgeAreaUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: RecordStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> KnowledgeAreaUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class KnowledgeAreaRead(BaseModel):
    id: str
    code: str
    name: str
    description: str | None
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class KnowledgeAreaList(BaseModel):
    items: list[KnowledgeAreaRead]
    total: int
    limit: int
    offset: int


class DefenceCallCreate(BaseModel):
    term_id: str = Field(min_length=1, max_length=36)
    code: str = Field(min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=200)
    kind: DefenceCallKind
    submission_deadline: datetime
    defence_starts_on: date
    defence_ends_on: date
    status: RecordStatus = RecordStatus.ACTIVE


class DefenceCallUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=32, pattern=CODE_PATTERN)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    kind: DefenceCallKind | None = None
    submission_deadline: datetime | None = None
    defence_starts_on: date | None = None
    defence_ends_on: date | None = None
    status: RecordStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> DefenceCallUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class DefenceCallRead(BaseModel):
    id: str
    term_id: str
    code: str
    name: str
    kind: DefenceCallKind
    submission_deadline: datetime
    defence_starts_on: date
    defence_ends_on: date
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class DefenceCallList(BaseModel):
    items: list[DefenceCallRead]
    total: int
    limit: int
    offset: int
