"""API schemas for eligibility decisions, attempts, and term outcomes."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from backend.shared.domain import (
    DefenceCallKind,
    EligibilityResult,
    EligibilitySource,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.text_limits import PARAGRAPH_MAX_CHARS, REFERENCE_MAX_CHARS


class EligibilityDecisionRead(BaseModel):
    id: str
    thesis_id: str
    student_id: str
    result: EligibilityResult
    source: EligibilitySource
    reason_code: str | None
    reason_text: str | None
    external_reference: str
    decided_at: datetime
    notified_at: datetime | None
    event_id: str | None
    reconciliation_event_id: str | None
    superseded_by_id: str | None
    correction_reason: str | None
    student_visible: bool
    version: int
    created_at: datetime
    updated_at: datetime


class EligibilityDecisionList(BaseModel):
    items: list[EligibilityDecisionRead]
    total: int
    limit: int
    offset: int


class EligibilityCandidateRead(BaseModel):
    thesis_id: str
    student_id: str
    student_registrar_user_id: str | None
    student_name: str
    student_short_name: str
    degree_codes: list[str]
    title: str
    effective_inscription_at: datetime


class EligibilityRunRead(BaseModel):
    term_id: str
    term_code: str
    term_name: str
    generated_at: datetime
    candidate_count: int
    candidates: list[EligibilityCandidateRead]


class ThesisTermOutcomeRead(BaseModel):
    id: str
    thesis_id: str
    term_id: str
    term_enrolment_id: str | None
    status: ThesisTermOutcomeStatus
    reason: str | None
    source_event_id: str | None
    source_attempt_id: str | None
    decided_at: datetime | None
    actor_user_id: str | None
    notification_reference: str | None
    version: int
    created_at: datetime
    updated_at: datetime


class ThesisAttemptRead(BaseModel):
    id: str
    term_enrolment_id: str
    thesis_id: str
    student_id: str
    term_id: str
    call_id: str
    status: ThesisAttemptStatus
    academic_record_reference: str | None
    enrolment_source: ThesisAttemptEnrolmentSource
    enrolment_confirmed_at: datetime
    registrar_event_id: str
    late_reason: str | None
    late_confirmation_reference: str | None
    additional_call_eligible_at: datetime | None
    cancellation_reason: str | None
    submitted_at: datetime | None
    approved_at: datetime | None
    expired_at: datetime | None
    expiry_reason: str | None
    defended_at: datetime | None
    closed_at: datetime | None
    close_reason: str | None
    cancelled_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime
    term_outcome: ThesisTermOutcomeRead | None = None


class ThesisAttemptList(BaseModel):
    items: list[ThesisAttemptRead]
    total: int
    limit: int
    offset: int


class TermEnrolmentAttemptSummary(BaseModel):
    id: str
    call_id: str
    call_code: str
    call_name: str
    call_kind: DefenceCallKind
    status: ThesisAttemptStatus
    enrolment_source: ThesisAttemptEnrolmentSource
    enrolment_confirmed_at: datetime
    additional_call_eligible_at: datetime | None
    cancellation_reason: str | None
    submitted_at: datetime | None
    approved_at: datetime | None
    expired_at: datetime | None
    expiry_reason: str | None
    defended_at: datetime | None
    closed_at: datetime | None
    close_reason: str | None
    cancelled_at: datetime | None
    version: int


class TermEnrolmentRead(BaseModel):
    id: str
    student_id: str
    thesis_id: str
    term_id: str
    status: TermEnrolmentStatus
    terminal_at: datetime | None
    terminal_reason: str | None
    replaced_from_enrolment_id: str | None
    replaced_by_enrolment_id: str | None
    version: int
    created_at: datetime
    updated_at: datetime
    attempts: list[TermEnrolmentAttemptSummary] = Field(default_factory=list)
    outcome: ThesisTermOutcomeRead | None = None


class TermEnrolmentList(BaseModel):
    items: list[TermEnrolmentRead]
    total: int
    limit: int
    offset: int


class TermEnrolmentRemove(BaseModel):
    reason: str = Field(min_length=1, max_length=PARAGRAPH_MAX_CHARS)
    version: int = Field(ge=1)


class TermEnrolmentReplace(BaseModel):
    reason: str = Field(min_length=1, max_length=PARAGRAPH_MAX_CHARS)
    version: int = Field(ge=1)
    student_id: str = Field(min_length=1, max_length=36)
    thesis_id: str = Field(min_length=1, max_length=36)
    term_id: str = Field(min_length=1, max_length=36)


class ThesisAttemptCancel(BaseModel):
    reason: str = Field(min_length=1, max_length=PARAGRAPH_MAX_CHARS)
    version: int = Field(ge=1)
    external_reference: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)


class TermCalendarAction(StrEnum):
    """The student's next action in the applicable term and call."""

    ENROL = "ENROL"
    WAIT_FOR_ELIGIBILITY = "WAIT_FOR_ELIGIBILITY"
    WAIT_FOR_WINDOW = "WAIT_FOR_WINDOW"
    ENROLLED = "ENROLLED"
    CONTACT_REGISTRAR = "CONTACT_REGISTRAR"
    TO_BE_CONFIRMED = "TO_BE_CONFIRMED"


class StudentTermCalendarCallRead(BaseModel):
    call_id: str
    code: str
    name: str
    kind: DefenceCallKind
    enrolment_opens_at: datetime
    enrolment_closes_at: datetime
    submission_deadline: datetime
    defence_starts_on: date
    defence_ends_on: date
    is_current: bool


class StudentTermCalendarRead(BaseModel):
    thesis_id: str | None
    academic_year_id: str | None
    academic_year_code: str | None
    term_id: str | None
    term_code: str | None
    term_name: str | None
    inscription_deadline: datetime | None
    timezone: str
    current_call_id: str | None
    next_action: TermCalendarAction
    calls: list[StudentTermCalendarCallRead]
