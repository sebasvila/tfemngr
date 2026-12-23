"""API schemas for registrar inscription tasks and events."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator

from backend.modules.enrolment.schemas import EligibilityDecisionRead, ThesisAttemptRead
from backend.shared.domain import (
    ConfidentialityStatus,
    DefenceCallKind,
    EligibilityResult,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarOutcome,
    RegistrarRejectionReason,
    RegistrarTaskItemStatus,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisAttemptEnrolmentSource,
    ThesisModality,
    ThesisStatus,
)
from backend.shared.text_limits import PARAGRAPH_MAX_CHARS, REFERENCE_MAX_CHARS


class RegistrarEventRead(BaseModel):
    id: str
    task_id: str | None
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
    degree_code: str | None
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
    external_reference: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)
    rejection_reason: RegistrarRejectionReason | None = None
    notes: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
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


class RegistrarEligibilityRecord(BaseModel):
    result: EligibilityResult
    reason_code: str | None = Field(default=None, max_length=40)
    reason_text: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    external_reference: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)
    decided_on: date
    supersedes_decision_id: str | None = Field(default=None, max_length=36)
    correction_reason: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    notes: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)

    @model_validator(mode="after")
    def _validate_result(self) -> RegistrarEligibilityRecord:
        if self.result is EligibilityResult.NOT_ELIGIBLE:
            if not (self.reason_code or "").strip():
                raise ValueError("reason_code is required for a negative result")
            if (self.reason_code or "").strip().upper() == "OTHER" and not (
                self.reason_text or ""
            ).strip():
                raise ValueError("reason_text is required when reason_code is OTHER")
        elif self.reason_code is not None or self.reason_text is not None:
            raise ValueError("a positive result cannot carry a rejection reason")
        if self.supersedes_decision_id and not (self.correction_reason or "").strip():
            raise ValueError("correction_reason is required when superseding a decision")
        return self


class RegistrarEnrolmentConfirm(BaseModel):
    term_id: str = Field(min_length=1, max_length=36)
    call_id: str = Field(min_length=1, max_length=36)
    enrolment_source: ThesisAttemptEnrolmentSource
    enrolled_on: date
    external_reference: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)
    late_reason: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    correction_reason: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    grant_eligibility: bool = False
    expected_attempt_id: str | None = Field(default=None, max_length=36)
    notes: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)

    @model_validator(mode="after")
    def _validate_late(self) -> RegistrarEnrolmentConfirm:
        if (
            self.enrolment_source is ThesisAttemptEnrolmentSource.LATE_ORDINARY
            and not (self.late_reason or "").strip()
        ):
            raise ValueError("late_reason is required for a late ordinary enrolment")
        return self


class RegistrarActionTermRead(BaseModel):
    id: str
    code: str
    name: str
    academic_year_id: str
    academic_year_code: str


class RegistrarActionCallRead(BaseModel):
    id: str
    term_id: str
    code: str
    name: str
    kind: DefenceCallKind
    enrolment_opens_at: datetime
    enrolment_closes_at: datetime


class RegistrarUninscription(BaseModel):
    reason: str = Field(min_length=1, max_length=PARAGRAPH_MAX_CHARS)
    version: int = Field(ge=1)
    external_reference: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    notes: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)


class RegistrarActionsRead(BaseModel):
    thesis_id: str
    thesis_status: ThesisStatus
    thesis_version: int
    student_id: str
    student_registrar_user_id: str | None
    degree_codes: list[str]
    terms: list[RegistrarActionTermRead]
    calls: list[RegistrarActionCallRead]
    eligibility: list[EligibilityDecisionRead]
    attempts: list[ThesisAttemptRead]
    inscription_task: RegistrarTaskRead | None
    can_record_eligibility: bool
    can_correct_eligibility: bool
    can_uninscribe: bool
    can_confirm_enrolment: bool
    can_cancel_enrolment: bool
    can_grant_eligibility: bool
    can_complete_inscription: bool


class CsvTemplateRead(BaseModel):
    id: str
    filename: str
    permission: str
    columns: list[str]


class CsvTemplateList(BaseModel):
    items: list[CsvTemplateRead]


class CsvImportRowRead(BaseModel):
    id: str
    batch_id: str
    row_number: int
    external_reference: str | None
    task_id: str | None
    status: str
    error_code: str | None
    error_field: str | None
    error_message: str | None
    thesis_id: str | None
    student_id: str | None
    teacher_id: str | None
    person_id: str | None
    term_id: str | None
    call_id: str | None
    event_id: str | None
    created_at: datetime
    updated_at: datetime


class CsvImportBatchRead(BaseModel):
    id: str
    template_id: str
    status: str
    file_name: str
    checksum: str
    file_size: int
    row_count: int
    valid_count: int
    invalid_count: int
    applied_count: int
    uploaded_by_user_id: str | None
    task_id: str | None
    error_code: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    applied_at: datetime | None


class CsvImportBatchDetail(CsvImportBatchRead):
    rows: list[CsvImportRowRead]


class CsvImportBatchList(BaseModel):
    items: list[CsvImportBatchRead]
    total: int
    limit: int
    offset: int
