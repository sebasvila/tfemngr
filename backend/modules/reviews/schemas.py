"""API schemas for P3.3 checks, schemes, reviews, and approvals."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from backend.modules.submissions.schemas import SubmissionVersionRead
from backend.shared.domain import (
    ApprovalKind,
    CheckOutcome,
    DegreeLevel,
    EvaluationSchemeStatus,
    EvaluationStatus,
    ExceptionalApprovalReasonCategory,
    ReviewRecordingMode,
    RubricKind,
    SubmissionCheckType,
    SubmissionStatus,
    ThesisAttemptStatus,
)
from backend.shared.text_limits import LINE_MAX_CHARS, PARAGRAPH_MAX_CHARS


def _strict_request() -> ConfigDict:
    return ConfigDict(extra="forbid")


class RubricDimensionInput(BaseModel):
    model_config = _strict_request()

    title: str = Field(min_length=1, max_length=LINE_MAX_CHARS)
    description: str = Field(min_length=1, max_length=PARAGRAPH_MAX_CHARS)
    weight_percent: int = Field(ge=1, le=100)


class AdvisorRubricInput(BaseModel):
    model_config = _strict_request()

    title: str = Field(min_length=1, max_length=LINE_MAX_CHARS)
    dimensions: list[RubricDimensionInput] = Field(default_factory=list)


class EvaluationSchemeCreate(BaseModel):
    model_config = _strict_request()

    level: DegreeLevel
    copy_from_scheme_id: str | None = None
    advisor_rubric: AdvisorRubricInput | None = None


class EvaluationSchemeUpdate(BaseModel):
    model_config = _strict_request()

    version: int = Field(ge=1)
    advisor_rubric: AdvisorRubricInput


class EvaluationSchemeActivate(BaseModel):
    model_config = _strict_request()

    version: int = Field(ge=1)


class RubricDimensionRead(BaseModel):
    id: str
    position: int
    title: str
    description: str
    weight_percent: int


class RubricRead(BaseModel):
    id: str
    kind: RubricKind
    title: str
    version: int
    dimensions: list[RubricDimensionRead] = Field(default_factory=list)


class EvaluationSchemeSummaryRead(BaseModel):
    id: str
    level: DegreeLevel
    version_number: int
    status: EvaluationSchemeStatus
    advisor_rubric_title: str
    advisor_dimension_count: int
    version: int
    created_at: datetime
    updated_at: datetime
    activated_at: datetime | None
    retired_at: datetime | None


class EvaluationSchemeRead(EvaluationSchemeSummaryRead):
    created_by_user_id: str | None
    activated_by_user_id: str | None
    retired_by_user_id: str | None
    advisor_weight_percent: int | None
    committee_weight_percent: int | None
    honors_threshold: Decimal | None
    rounding_rule: str | None
    advisor_rubric: RubricRead
    committee_rubric: RubricRead | None


class EvaluationSchemeList(BaseModel):
    items: list[EvaluationSchemeSummaryRead]
    total: int
    limit: int
    offset: int


class CheckDeclarationUpsert(BaseModel):
    model_config = _strict_request()

    check_type: SubmissionCheckType
    outcome: CheckOutcome
    notes: str | None = None
    expected_version: int | None = Field(default=None, ge=1)


class CheckResultRead(BaseModel):
    id: str
    submission_version_id: str
    check_type: SubmissionCheckType
    outcome: CheckOutcome
    notes: str | None
    recorded_by_user_id: str | None
    recorded_at: datetime
    recording_mode: ReviewRecordingMode
    exceptional_approval_id: str | None
    version: int
    created_at: datetime
    updated_at: datetime


class EvaluationScoreInput(BaseModel):
    model_config = _strict_request()

    dimension_id: str
    score: Decimal


class AdvisorEvaluationSave(BaseModel):
    model_config = _strict_request()

    expected_version: int | None = Field(default=None, ge=1)
    scores: list[EvaluationScoreInput] = Field(default_factory=list)


class AdvisorEvaluationSubmit(BaseModel):
    model_config = _strict_request()

    expected_version: int = Field(ge=1)


class EvaluationDimensionRead(BaseModel):
    dimension_id: str
    position: int
    title: str
    description: str
    weight_percent: int
    score: str | None


class AdvisorEvaluationRead(BaseModel):
    id: str
    submission_version_id: str
    evaluation_scheme_id: str
    scheme_level: DegreeLevel
    scheme_version_number: int
    rubric_id: str
    status: EvaluationStatus
    dimensions: list[EvaluationDimensionRead] = Field(default_factory=list)
    score: str | None
    created_by_user_id: str | None
    updated_by_user_id: str | None
    completed_by_user_id: str | None
    frozen_by_user_id: str | None
    exceptional_approval_id: str | None
    version: int
    completed_at: datetime | None
    frozen_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PrivateNoticeUpdate(BaseModel):
    model_config = _strict_request()

    expected_version: int | None = Field(default=None, ge=1)
    content: str | None = None


class PrivateApproverNoticeRead(BaseModel):
    id: str
    submission_version_id: str
    content: str
    created_by_user_id: str | None
    updated_by_user_id: str | None
    recording_mode: ReviewRecordingMode
    exceptional_approval_id: str | None
    frozen_at: datetime | None
    frozen_by_user_id: str | None
    version: int
    created_at: datetime
    updated_at: datetime


class PrivateNoticeUpdateRead(BaseModel):
    notice: PrivateApproverNoticeRead | None


class ApproverSubmissionRead(BaseModel):
    attempt_id: str
    submission_id: str
    submission_version_id: str
    version_number: int
    thesis_id: str
    thesis_title: str
    student_id: str
    student_display_name: str
    degree_code: str
    degree_level: DegreeLevel
    call_id: str
    call_code: str
    call_kind: str
    submission_deadline: datetime
    checks_complete: bool
    evaluation_status: EvaluationStatus | None
    private_notice_present: bool


class ApproverSubmissionList(BaseModel):
    items: list[ApproverSubmissionRead]
    total: int
    limit: int
    offset: int


class ApproverReviewRead(BaseModel):
    attempt_id: str
    submission_id: str
    attempt_status: ThesisAttemptStatus
    submission_status: SubmissionStatus
    submission_deadline: datetime
    version: SubmissionVersionRead
    checks: list[CheckResultRead] = Field(default_factory=list)
    evaluation: AdvisorEvaluationRead | None
    private_notice: PrivateApproverNoticeRead | None
    can_edit: bool
    can_approve: bool


class NormalApprovalRequest(BaseModel):
    model_config = _strict_request()

    expected_attempt_version: int = Field(ge=1)


class ExceptionalCheckInput(BaseModel):
    model_config = _strict_request()

    check_type: SubmissionCheckType
    outcome: CheckOutcome
    notes: str | None = None


class ExceptionalEvaluationInput(BaseModel):
    model_config = _strict_request()

    scores: list[EvaluationScoreInput] = Field(default_factory=list)


class ExceptionalApprovalRequest(BaseModel):
    model_config = _strict_request()

    reason_category: ExceptionalApprovalReasonCategory
    reason: str
    expected_attempt_version: int = Field(ge=1)
    checks: list[ExceptionalCheckInput] = Field(default_factory=list)
    evaluation: ExceptionalEvaluationInput | None = None
    private_notice: str | None = None


class ExceptionalApprovalRead(BaseModel):
    id: str
    attempt_id: str
    submission_version_id: str
    approved_by_user_id: str | None
    original_approver_teacher_id: str | None
    reason_category: ExceptionalApprovalReasonCategory
    reason: str
    previous_attempt_status: str
    previous_additional_call_eligible_at: datetime | None
    submission_deadline: datetime
    deadline_override: bool
    approved_at: datetime
    created_at: datetime


class ExceptionalReviewRead(BaseModel):
    attempt_id: str
    attempt_status: ThesisAttemptStatus
    attempt_version: int
    submission_id: str
    version: SubmissionVersionRead
    submission_deadline: datetime
    deadline_override: bool
    checks: list[CheckResultRead] = Field(default_factory=list)
    missing_check_types: list[SubmissionCheckType] = Field(default_factory=list)
    evaluation: AdvisorEvaluationRead | None
    evaluation_reusable: bool
    private_notice: PrivateApproverNoticeRead | None
    private_notice_reusable: bool
    original_approver_teacher_id: str | None
    original_approver_display_name: str | None
    can_approve: bool


class ApprovalResultRead(BaseModel):
    submission_id: str
    attempt_id: str
    version_id: str
    approval_kind: ApprovalKind
    approved_at: datetime
    previous_attempt_status: str
    attempt_status: ThesisAttemptStatus
    submission_status: SubmissionStatus
    version: SubmissionVersionRead
    checks: list[CheckResultRead] = Field(default_factory=list)
    evaluation: AdvisorEvaluationRead
    private_notice: PrivateApproverNoticeRead | None
    exceptional_approval: ExceptionalApprovalRead | None
