"""API schemas for thesis topics and confidentiality."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator

from backend.shared.domain import (
    ConfidentialityReason,
    ConfidentialityStatus,
    DegreeKind,
    DegreeLevel,
    RegistrarRejectionReason,
    ThesisModality,
    ThesisStatus,
    ThesisTopicStatus,
)
from backend.shared.text_limits import (
    CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS,
    LINE_MAX_CHARS,
    PAGE_MAX_CHARS,
    PARAGRAPH_MAX_CHARS,
)


class TopicDegreeRead(BaseModel):
    id: str
    code: str
    name: str
    level: DegreeLevel
    kind: DegreeKind
    tfe_credits: int | None


class TopicAreaRead(BaseModel):
    id: str
    code: str
    name: str


class TopicCoadvisorRead(BaseModel):
    teacher_id: str | None
    external_person_id: str | None
    display_name: str
    short_name: str
    organisation: str | None
    email: str | None = None


class TopicExternalAdvisorRead(BaseModel):
    external_person_id: str
    display_name: str
    short_name: str
    organisation: str
    email: str


class ConfidentialityRead(BaseModel):
    id: str
    topic_id: str
    topic_title: str
    owner_name: str
    owner_short_name: str
    reason: ConfidentialityReason
    justification: str
    status: ConfidentialityStatus
    window_months: int
    decision_note: str | None
    decided_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class TopicCreate(BaseModel):
    title: str = Field(min_length=1, max_length=LINE_MAX_CHARS)
    abstract: str = Field(min_length=1, max_length=PAGE_MAX_CHARS)
    modality: ThesisModality
    main_area_id: str = Field(min_length=1, max_length=36)
    secondary_area_id: str | None = Field(default=None, max_length=36)
    degree_ids: list[str] = Field(min_length=1, max_length=50)
    coadvisor_teacher_id: str | None = Field(default=None, max_length=36)
    coadvisor_external_person_id: str | None = Field(default=None, max_length=36)
    external_advisor_id: str | None = Field(default=None, max_length=36)


class TopicUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=LINE_MAX_CHARS)
    abstract: str | None = Field(default=None, min_length=1, max_length=PAGE_MAX_CHARS)
    modality: ThesisModality | None = None
    main_area_id: str | None = Field(default=None, min_length=1, max_length=36)
    secondary_area_id: str | None = Field(default=None, max_length=36)
    degree_ids: list[str] | None = Field(default=None, min_length=1, max_length=50)
    coadvisor_teacher_id: str | None = Field(default=None, max_length=36)
    coadvisor_external_person_id: str | None = Field(default=None, max_length=36)
    external_advisor_id: str | None = Field(default=None, max_length=36)
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> TopicUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class TopicThesisRead(BaseModel):
    """The thesis created from a topic, as the teacher's assigned rows need it."""

    id: str
    student_name: str
    student_short_name: str
    degree_codes: list[str]
    primary_degree_code: str | None
    status: ThesisStatus
    registrar_reference: str | None
    registrar_confirmed_at: datetime | None
    registrar_rejection_reason: RegistrarRejectionReason | None = None
    registrar_rejected_at: datetime | None = None


class TopicRead(BaseModel):
    id: str
    owner_teacher_id: str
    owner_name: str
    owner_short_name: str
    owner_email: str
    title: str
    abstract: str
    modality: ThesisModality
    status: ThesisTopicStatus
    main_area: TopicAreaRead
    secondary_area: TopicAreaRead | None
    degrees: list[TopicDegreeRead]
    coadvisor: TopicCoadvisorRead | None
    external_advisor: TopicExternalAdvisorRead | None
    confidentiality: ConfidentialityRead | None
    last_interest_at: datetime | None
    thesis: TopicThesisRead | None = None
    version: int
    created_at: datetime
    updated_at: datetime


class OverviewConfidentialityFilter(StrEnum):
    """Confidentiality filter shared by the TFE overview reads."""

    NOT_CONFIDENTIAL = "NOT_CONFIDENTIAL"
    APPROVED = "APPROVED"
    PENDING = "PENDING"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


class TopicList(BaseModel):
    items: list[TopicRead]
    total: int
    limit: int
    offset: int
    status_counts: dict[str, int] = Field(default_factory=dict)


class TopicOverviewRead(BaseModel):
    id: str
    title: str
    abstract: str
    owner_name: str
    owner_short_name: str
    modality: ThesisModality
    main_area: TopicAreaRead
    secondary_area: TopicAreaRead | None
    degree_codes: list[str]
    coadvisor: TopicCoadvisorRead | None
    external_advisor: TopicExternalAdvisorRead | None
    confidentiality_status: ConfidentialityStatus | None
    embargo_months: int | None


class TopicOverviewList(BaseModel):
    items: list[TopicOverviewRead]
    total: int
    limit: int
    offset: int
    degrees: list[str] = Field(default_factory=list)


class TopicAdvisorOption(BaseModel):
    id: str
    display_name: str
    email: str
    organisation: str | None
    degree_ids: list[str]


class TopicAdvisorGroup(StrEnum):
    TEACHER = "teacher"
    EXTERNAL = "external"


class TopicAdvisorOptionList(BaseModel):
    items: list[TopicAdvisorOption]
    total: int
    limit: int
    offset: int


class TopicFormOptions(BaseModel):
    current_teacher_id: str
    degrees: list[TopicDegreeRead]
    areas: list[TopicAreaRead]


class ConfidentialityRequestCreate(BaseModel):
    reason: ConfidentialityReason
    justification: str = Field(
        min_length=CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS, max_length=PAGE_MAX_CHARS
    )


class ConfidentialityDecision(BaseModel):
    decision: ConfidentialityStatus
    note: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    version: int = Field(ge=1)


class ConfidentialityList(BaseModel):
    items: list[ConfidentialityRead]
    total: int
    limit: int
    offset: int
