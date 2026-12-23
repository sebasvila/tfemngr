"""API models for academic reference data."""

from __future__ import annotations

from datetime import date, datetime, time

from pydantic import BaseModel, Field, model_validator

from backend.modules.committees.policy import COMMITTEE_ISSUE_CUTOFF_WEEKS_MAX
from backend.shared.domain import (
    DefenceCallKind,
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    RoomBlackoutScope,
)
from backend.shared.text_limits import (
    CODE_MAX_CHARS,
    LINE_MAX_CHARS,
    PARAGRAPH_MAX_CHARS,
    REFERENCE_MAX_CHARS,
)

CODE_PATTERN = rf"^[A-Za-z0-9][A-Za-z0-9._-]{{0,{CODE_MAX_CHARS - 1}}}$"


class AcademicYearCreate(BaseModel):
    code: str = Field(min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)
    starts_on: date
    ends_on: date
    status: RecordStatus = RecordStatus.ACTIVE


class AcademicYearUpdate(BaseModel):
    code: str | None = Field(
        default=None, min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN
    )
    name: str | None = Field(default=None, min_length=1, max_length=REFERENCE_MAX_CHARS)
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
    code: str = Field(min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)
    sequence: int = Field(ge=1, le=12)
    starts_on: date
    ends_on: date
    inscription_deadline: datetime
    enrolment_opens_at: datetime
    enrolment_closes_at: datetime
    status: RecordStatus = RecordStatus.ACTIVE


class TermUpdate(BaseModel):
    code: str | None = Field(
        default=None, min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN
    )
    name: str | None = Field(default=None, min_length=1, max_length=REFERENCE_MAX_CHARS)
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
    code: str = Field(min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=LINE_MAX_CHARS)
    level: DegreeLevel
    kind: DegreeKind = DegreeKind.SINGLE
    tfe_credits: int | None = Field(default=None, ge=1, le=999)
    base_degree_ids: list[str] = Field(default_factory=list, max_length=2)
    status: RecordStatus = RecordStatus.ACTIVE


class DegreeUpdate(BaseModel):
    code: str | None = Field(
        default=None, min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN
    )
    name: str | None = Field(default=None, min_length=1, max_length=LINE_MAX_CHARS)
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
    code: str = Field(min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=LINE_MAX_CHARS)
    description: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    status: RecordStatus = RecordStatus.ACTIVE


class KnowledgeAreaUpdate(BaseModel):
    code: str | None = Field(
        default=None, min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN
    )
    name: str | None = Field(default=None, min_length=1, max_length=LINE_MAX_CHARS)
    description: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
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


class RoomCreate(BaseModel):
    code: str = Field(min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)
    concurrent_defences: int = Field(default=1, ge=1, le=100)
    status: RecordStatus = RecordStatus.ACTIVE


class RoomUpdate(BaseModel):
    code: str | None = Field(
        default=None, min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN
    )
    name: str | None = Field(default=None, min_length=1, max_length=REFERENCE_MAX_CHARS)
    concurrent_defences: int | None = Field(default=None, ge=1, le=100)
    status: RecordStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> RoomUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class RoomRead(BaseModel):
    id: str
    code: str
    name: str
    concurrent_defences: int
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class RoomList(BaseModel):
    items: list[RoomRead]
    total: int
    limit: int
    offset: int


class DefenceSlotPatternCreate(BaseModel):
    start_time: time
    end_time: time
    slot_size_minutes: int = Field(ge=1, le=1440)
    excluded_dates: list[date] = Field(default_factory=list)


class DefenceSlotPatternRead(BaseModel):
    id: str
    call_id: str
    start_time: time
    end_time: time
    slot_size_minutes: int
    excluded_dates: list[date]
    version: int
    created_at: datetime
    updated_at: datetime


class DefenceSlotPatternList(BaseModel):
    items: list[DefenceSlotPatternRead]
    total: int
    limit: int
    offset: int


class DefenceSlotRead(BaseModel):
    id: str
    call_id: str
    pattern_id: str
    slot_date: date
    start_time: time
    end_time: time
    created_at: datetime


class DefenceSlotList(BaseModel):
    items: list[DefenceSlotRead]
    total: int
    limit: int
    offset: int


class RoomBlackoutCreate(BaseModel):
    room_id: str = Field(min_length=1, max_length=36)
    scope: RoomBlackoutScope = RoomBlackoutScope.SLOTS
    slot_date: date | None = None
    slot_ids: list[str] = Field(default_factory=list, max_length=200)
    reason: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)

    @model_validator(mode="after")
    def _validate_scope(self) -> RoomBlackoutCreate:
        if self.scope is RoomBlackoutScope.SLOTS:
            if not self.slot_ids:
                raise ValueError("slot_ids is required for the SLOTS scope")
            if self.slot_date is not None:
                raise ValueError("slot_date is only used with the DAY scope")
        elif self.scope is RoomBlackoutScope.DAY:
            if self.slot_date is None:
                raise ValueError("slot_date is required for the DAY scope")
            if self.slot_ids:
                raise ValueError("slot_ids is only used with the SLOTS scope")
        elif self.slot_date is not None or self.slot_ids:
            raise ValueError("CALL scope does not accept slot_date or slot_ids")
        return self


class RoomBlackoutRead(BaseModel):
    id: str
    room_id: str
    call_id: str
    slot_id: str
    slot_date: date
    start_time: time
    end_time: time
    reason: str
    created_at: datetime


class RoomBlackoutList(BaseModel):
    items: list[RoomBlackoutRead]
    total: int
    limit: int
    offset: int


class RoomBlackoutCreateResult(BaseModel):
    items: list[RoomBlackoutRead]
    total: int
    created: int
    already_blocked: int
    conflicted: int


class DefenceCallCreate(BaseModel):
    term_id: str = Field(min_length=1, max_length=36)
    code: str = Field(min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)
    kind: DefenceCallKind
    submission_deadline: datetime
    enrolment_opens_at: datetime | None = None
    enrolment_closes_at: datetime | None = None
    defence_starts_on: date
    defence_ends_on: date
    consecutive_service_limit: int | None = Field(default=None, ge=1)
    max_simultaneous_defences: int | None = Field(default=None, ge=1)
    solver_time_limit_seconds: int | None = Field(default=None, ge=1)
    issue_cutoff_weeks: int | None = Field(
        default=None,
        ge=0,
        le=COMMITTEE_ISSUE_CUTOFF_WEEKS_MAX,
    )
    status: RecordStatus = RecordStatus.ACTIVE


class DefenceCallUpdate(BaseModel):
    code: str | None = Field(
        default=None, min_length=1, max_length=CODE_MAX_CHARS, pattern=CODE_PATTERN
    )
    name: str | None = Field(default=None, min_length=1, max_length=REFERENCE_MAX_CHARS)
    kind: DefenceCallKind | None = None
    submission_deadline: datetime | None = None
    enrolment_opens_at: datetime | None = None
    enrolment_closes_at: datetime | None = None
    defence_starts_on: date | None = None
    defence_ends_on: date | None = None
    consecutive_service_limit: int | None = Field(default=None, ge=1)
    max_simultaneous_defences: int | None = Field(default=None, ge=1)
    solver_time_limit_seconds: int | None = Field(default=None, ge=1)
    issue_cutoff_weeks: int | None = Field(
        default=None,
        ge=0,
        le=COMMITTEE_ISSUE_CUTOFF_WEEKS_MAX,
    )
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
    enrolment_opens_at: datetime
    enrolment_closes_at: datetime
    defence_starts_on: date
    defence_ends_on: date
    consecutive_service_limit: int | None
    max_simultaneous_defences: int | None
    solver_time_limit_seconds: int | None
    issue_cutoff_weeks: int
    issue_cutoff_date: date
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class DefenceCallList(BaseModel):
    items: list[DefenceCallRead]
    total: int
    limit: int
    offset: int
