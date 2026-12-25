"""API schemas for committee runs, committees, and members."""

from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from backend.shared.domain import (
    CommitteeIssueStatus,
    CommitteeMemberRole,
    CommitteeReplacementMode,
    CommitteeReplacementScope,
    CommitteeReplacementStatus,
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    CommitteeStatus,
    DefenceAppointmentState,
    ThesisModality,
)
from backend.shared.text_limits import PARAGRAPH_MAX_CHARS


class CommitteeMemberRead(BaseModel):
    id: str
    committee_id: str
    teacher_id: str
    display_name: str
    role: CommitteeMemberRole
    full_time_snapshot: bool
    area_ids: list[str]
    degree_ids: list[str]
    service_count: int
    weighted_load: Decimal
    rule_trace: dict[str, Any]
    version: int
    created_at: datetime
    updated_at: datetime


class CommitteeMemberSummaryRead(BaseModel):
    id: str
    teacher_id: str
    display_name: str
    role: CommitteeMemberRole


class CommitteeRead(BaseModel):
    id: str
    run_id: str
    attempt_id: str
    thesis_id: str
    term_id: str
    call_id: str
    status: CommitteeStatus
    policy_version: str
    reused_from_committee_id: str | None
    superseded_by_id: str | None
    members: list[CommitteeMemberRead]
    version: int
    created_at: datetime
    updated_at: datetime


class CommitteeSummaryRead(BaseModel):
    id: str
    run_id: str
    attempt_id: str
    thesis_id: str
    thesis_title: str
    student_id: str
    student_name: str
    term_id: str
    call_id: str
    status: CommitteeStatus
    policy_version: str
    reused_from_committee_id: str | None
    superseded_by_id: str | None
    member_count: int
    members: list[CommitteeMemberSummaryRead]
    version: int
    created_at: datetime
    updated_at: datetime


class CommitteeSummaryList(BaseModel):
    items: list[CommitteeSummaryRead]
    total: int
    limit: int
    offset: int


class CommitteeDiagnosticRead(BaseModel):
    code: str
    attempt_id: str | None
    thesis_id: str | None
    message: str
    blocking_rules: list[str]


class CommitteeRunRead(BaseModel):
    id: str
    call_id: str
    term_id: str
    scope: CommitteeRunScope
    trigger: CommitteeRunTrigger
    status: CommitteeRunStatus
    policy_version: str
    parameters: dict[str, Any]
    target_count: int
    assigned_count: int
    reused_count: int
    diagnostic_count: int
    diagnostics: list[CommitteeDiagnosticRead]
    committees: list[CommitteeRead]
    scope_limited: bool = False
    requested_by_user_id: str | None
    started_at: datetime | None
    completed_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class CommitteeRunSummaryRead(BaseModel):
    id: str
    call_id: str
    term_id: str
    scope: CommitteeRunScope
    trigger: CommitteeRunTrigger
    status: CommitteeRunStatus
    policy_version: str
    target_count: int
    assigned_count: int
    reused_count: int
    diagnostic_count: int
    requested_by_user_id: str | None
    started_at: datetime | None
    completed_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class CommitteeRunList(BaseModel):
    items: list[CommitteeRunSummaryRead]
    total: int
    limit: int
    offset: int


class CommitteeCallRead(BaseModel):
    id: str
    code: str
    name: str
    term_id: str
    status: str


class CommitteeCallList(BaseModel):
    items: list[CommitteeCallRead]


class CommitteeConsoleRead(BaseModel):
    calls: CommitteeCallList
    default_call_id: str | None
    runs: CommitteeRunList
    committees: CommitteeSummaryList


class CommitteeRunCreate(BaseModel):
    scope: CommitteeRunScope
    trigger: CommitteeRunTrigger
    attempt_id: str | None = None


class CommitteeIssueCreate(BaseModel):
    committee_member_id: str | None = None
    reason: str = Field(min_length=1, max_length=PARAGRAPH_MAX_CHARS)


class CommitteeIssueRead(BaseModel):
    id: str
    committee_id: str
    committee_member_id: str | None
    teacher_id: str
    created_by_user_id: str | None
    decided_by_user_id: str | None
    decided_at: datetime | None
    decision_reason: str | None
    reason: str
    status: CommitteeIssueStatus
    version: int
    created_at: datetime
    updated_at: datetime


class CommitteeIssueDecision(BaseModel):
    version: int = Field(ge=1)


class CommitteeIssueDismiss(BaseModel):
    version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)


class CommitteeReplacementCreate(BaseModel):
    issue_id: str | None = Field(
        default=None,
        description=(
            "Must be omitted. Issue-linked replacements are created by accepting a committee issue."
        ),
    )
    mode: CommitteeReplacementMode | None = None
    scope: CommitteeReplacementScope = CommitteeReplacementScope.SINGLE_MEMBER
    replaced_committee_member_id: str | None = None
    requested_teacher_id: str | None = None
    reason: str = Field(min_length=1, max_length=PARAGRAPH_MAX_CHARS)


class CommitteeReplacementRetry(BaseModel):
    version: int = Field(ge=1)
    mode: CommitteeReplacementMode | None = None


class CommitteeReplacementReject(BaseModel):
    version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)


class CommitteeReplacementRead(BaseModel):
    id: str
    issue_id: str | None
    issue: CommitteeIssueRead | None
    old_committee_id: str
    new_committee_id: str | None
    old_appointment_id: str | None
    new_appointment_id: str | None
    run_id: str | None
    mode: CommitteeReplacementMode
    scope: CommitteeReplacementScope
    replaced_committee_member_id: str | None
    requested_teacher_id: str | None
    requested_teacher_name: str | None
    status: CommitteeReplacementStatus
    reason: str
    decision_reason: str | None
    requested_by_user_id: str | None
    completed_by_user_id: str | None
    completed_at: datetime | None
    revalidation: dict[str, Any]
    diagnostics: list[CommitteeDiagnosticRead]
    old_committee: CommitteeRead | None
    new_committee: CommitteeRead | None
    version: int
    created_at: datetime
    updated_at: datetime


class CommitteeIssueDecisionRead(BaseModel):
    issue: CommitteeIssueRead
    replacement: CommitteeReplacementRead | None = None


class MyCommitteeAppointmentRead(BaseModel):
    id: str
    state: DefenceAppointmentState
    slot_id: str
    slot_date: date
    start_time: time
    end_time: time
    room_id: str
    room_code: str
    room_name: str


class MyCommitteeIssueRead(BaseModel):
    id: str
    status: CommitteeIssueStatus
    reason: str
    decision_reason: str | None
    created_at: datetime


class MyCommitteeReplacementRead(BaseModel):
    id: str
    status: CommitteeReplacementStatus
    mode: CommitteeReplacementMode
    scope: CommitteeReplacementScope
    old_committee_id: str
    new_committee_id: str | None
    old_appointment_id: str | None
    new_appointment_id: str | None
    created_at: datetime
    completed_at: datetime | None


class MyCommitteeOtherMemberRead(BaseModel):
    teacher_id: str
    role: CommitteeMemberRole
    short_name: str
    full_name: str


class MyCommitteeRead(BaseModel):
    committee_id: str
    call_id: str
    term_id: str
    attempt_id: str
    thesis_id: str
    thesis_title: str
    modality: ThesisModality | None
    student_id: str
    student_name: str
    student_full_name: str
    call_name: str
    role: CommitteeMemberRole | None
    member_id: str | None
    committee_status: CommitteeStatus
    member_count: int
    other_members: list[MyCommitteeOtherMemberRead]
    is_past: bool
    appointment: MyCommitteeAppointmentRead | None
    issue: MyCommitteeIssueRead | None
    replacement: MyCommitteeReplacementRead | None
    issue_cutoff_weeks: int
    issue_cutoff_date: date
    issue_window_open: bool
    version: int
    created_at: datetime
    updated_at: datetime


class MyCommitteeList(BaseModel):
    items: list[MyCommitteeRead]
    total: int
    limit: int
    offset: int


class CommitteeIssueSummaryRead(BaseModel):
    id: str
    committee_id: str
    thesis_id: str
    thesis_title: str
    call_name: str
    committee_member_id: str | None
    teacher_id: str
    teacher_name: str
    member_role: CommitteeMemberRole | None
    reason: str
    status: CommitteeIssueStatus
    decided_by_user_id: str | None
    decided_at: datetime | None
    decision_reason: str | None
    replacement_id: str | None
    replacement_status: CommitteeReplacementStatus | None
    replacement_mode: CommitteeReplacementMode | None
    version: int
    created_at: datetime
    updated_at: datetime


class CommitteeIssueList(BaseModel):
    items: list[CommitteeIssueSummaryRead]
    total: int
    limit: int
    offset: int


class CommitteeReplacementSummaryRead(BaseModel):
    id: str
    issue_id: str | None
    old_committee_id: str
    thesis_id: str
    thesis_title: str
    call_name: str
    replaced_teacher_name: str | None
    replaced_member_role: CommitteeMemberRole | None
    new_committee_id: str | None
    old_appointment_id: str | None
    new_appointment_id: str | None
    run_id: str | None
    mode: CommitteeReplacementMode
    scope: CommitteeReplacementScope
    replaced_committee_member_id: str | None
    requested_teacher_id: str | None
    requested_teacher_name: str | None
    status: CommitteeReplacementStatus
    reason: str
    decision_reason: str | None
    requested_by_user_id: str | None
    completed_by_user_id: str | None
    completed_at: datetime | None
    diagnostic_count: int
    version: int
    created_at: datetime
    updated_at: datetime


class CommitteeReplacementList(BaseModel):
    items: list[CommitteeReplacementSummaryRead]
    total: int
    limit: int
    offset: int


class CommitteeReplacementCandidateRead(BaseModel):
    teacher_id: str
    display_name: str
    email: str


class CommitteeReplacementCandidateList(BaseModel):
    items: list[CommitteeReplacementCandidateRead]
    total: int
