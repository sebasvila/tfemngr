"""API schemas for registrar inscription tasks and events."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from backend.shared.domain import (
    ConfidentialityStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarOutcome,
    RegistrarRejectionReason,
    RegistrarTaskItemStatus,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisModality,
    ThesisStatus,
)


class RegistrarEventRead(BaseModel):
    id: str
    task_id: str
    item_id: str | None
    thesis_id: str | None
    student_id: str | None
    teacher_id: str | None
    person_id: str | None
    event_type: RegistrarEventType
    status: RegistrarEventStatus
    external_reference: str
    academic_year_id: str | None
    rejection_reason: RegistrarRejectionReason | None
    notes: str | None
    created_by_user_id: str | None
    created_at: datetime
    applied_at: datetime | None


class RegistrarTaskItemRead(BaseModel):
    id: str
    task_id: str
    item_type: RegistrarTaskItemType
    status: RegistrarTaskItemStatus
    external_reference: str
    csv_row_id: str | None
    event_id: str | None
    thesis_id: str | None
    student_id: str | None
    teacher_id: str | None
    person_id: str | None
    term_id: str | None
    call_id: str | None
    error_code: str | None
    error_message: str | None
    version: int
    created_at: datetime
    updated_at: datetime


class RegistrarTaskRead(BaseModel):
    id: str
    task_type: RegistrarTaskType
    status: RegistrarTaskStatus
    thesis_id: str | None
    thesis_status: ThesisStatus | None
    student_registrar_user_id: str | None
    student_name: str | None
    student_short_name: str | None
    degree_codes: list[str]
    title: str | None
    modality: ThesisModality | None
    credits: int | None
    approver_name: str | None
    confidentiality_status: ConfidentialityStatus | None
    academic_year_id: str | None
    academic_year_code: str | None
    external_reference: str | None
    rejection_reason: RegistrarRejectionReason | None
    notes: str | None
    completed_by_user_id: str | None
    completed_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class RegistrarTaskDetail(RegistrarTaskRead):
    events: list[RegistrarEventRead]
    items: list[RegistrarTaskItemRead]


class RegistrarTaskList(BaseModel):
    items: list[RegistrarTaskRead]
    total: int
    limit: int
    offset: int


class RegistrarTaskComplete(BaseModel):
    outcome: RegistrarOutcome
    academic_year_id: str = Field(min_length=1, max_length=36)
    external_reference: str = Field(min_length=1, max_length=80)
    rejection_reason: RegistrarRejectionReason | None = None
    notes: str | None = Field(default=None, max_length=4000)
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _validate_outcome(self) -> RegistrarTaskComplete:
        if self.outcome is RegistrarOutcome.REJECTED:
            if self.rejection_reason is None:
                raise ValueError("rejection_reason is required when rejecting")
            if not (self.notes or "").strip():
                raise ValueError("notes are required when rejecting")
        elif self.rejection_reason is not None:
            raise ValueError("rejection_reason is only valid when rejecting")
        return self
