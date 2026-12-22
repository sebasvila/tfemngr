"""API schemas for topic requests and theses."""

from __future__ import annotations

from datetime import date, datetime, time
from enum import StrEnum

from pydantic import BaseModel, Field

from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeStatus,
    ConfidentialityStatus,
    DefenceAppointmentState,
    DefenceCallKind,
    RegistrarRejectionReason,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisModality,
    ThesisStatus,
    ThesisSupervisorRole,
    ThesisTopicStatus,
    ThesisVisibleState,
    TopicRequestClosedReason,
    TopicRequestStatus,
)


class RequestListWorkspace(StrEnum):
    """Profile context used to scope a topic-request list."""

    STUDENT = "STUDENT"
    TEACHER = "TEACHER"


class ThesisProgressScope(StrEnum):
    """Which current theses a reader asked for."""

    MINE = "MINE"
    ALL = "ALL"


class TopicRequestRead(BaseModel):
    id: str
    topic_id: str
    topic_title: str
    student_id: str
    student_name: str
    student_short_name: str
    student_email: str
    degree_id: str
    degree_code: str
    status: TopicRequestStatus
    closed_reason: TopicRequestClosedReason | None = None
    topic_status: ThesisTopicStatus
    thesis_id: str | None
    thesis_status: ThesisStatus | None = None
    thesis_registrar_rejection: bool = False
    version: int
    created_at: datetime
    updated_at: datetime


class TopicRequestList(BaseModel):
    items: list[TopicRequestRead]
    total: int
    limit: int
    offset: int


class ThesisAreaRead(BaseModel):
    id: str
    code: str
    name: str


class ThesisDegreeRead(BaseModel):
    degree_id: str
    kind: ThesisDegreeKind
    code: str
    name: str
    level: str
    tfe_credits: int


class ThesisSupervisorRead(BaseModel):
    role: ThesisSupervisorRole
    teacher_id: str | None
    external_person_id: str | None
    display_name: str
    organisation: str | None
    email: str | None


class ThesisYourRoleRead(BaseModel):
    """The signed-in teacher's supervisory relation to the thesis."""

    role: ThesisSupervisorRole
    can_act: bool


class ThesisAgreementRead(BaseModel):
    id: str
    student_accepted_at: datetime | None
    approver_accepted_at: datetime | None
    student_accepted_by_user_id: str | None
    approver_accepted_by_user_id: str | None
    student_accepted_thesis_version: int | None
    approver_accepted_thesis_version: int | None
    version: int


class ThesisRegistrarRejectionRead(BaseModel):
    reason: RegistrarRejectionReason
    notes: str | None
    external_reference: str
    rejected_at: datetime


class ThesisCommitteeMemberRead(BaseModel):
    member_id: str
    teacher_id: str
    display_name: str
    role: CommitteeMemberRole


class ThesisCommitteeRead(BaseModel):
    id: str
    status: CommitteeStatus
    created_at: datetime
    members: list[ThesisCommitteeMemberRead]


class ThesisDefenceRead(BaseModel):
    id: str
    state: DefenceAppointmentState
    slot_date: date
    start_time: time
    end_time: time
    room_code: str
    room_name: str
    call_code: str
    call_name: str
    confirmed_at: datetime | None


class ThesisEnrolmentRead(BaseModel):
    attempt_id: str
    source: ThesisAttemptEnrolmentSource
    enrolment_confirmed_at: datetime
    call_code: str
    call_name: str
    call_kind: DefenceCallKind
    term_code: str
    term_name: str
    academic_year_code: str


class ThesisAppointmentHistoryRead(BaseModel):
    id: str
    state: DefenceAppointmentState
    slot_date: date
    start_time: time
    end_time: time
    room_code: str
    room_name: str
    call_code: str
    call_name: str
    confirmed_at: datetime | None
    cancelled_at: datetime | None
    cancel_reason: str | None
    superseded_by_id: str | None


class ThesisAttemptHistoryRead(BaseModel):
    id: str
    term_enrolment_id: str
    call_id: str
    call_code: str
    call_name: str
    call_kind: DefenceCallKind
    status: ThesisAttemptStatus
    enrolment_source: ThesisAttemptEnrolmentSource
    enrolment_confirmed_at: datetime
    additional_call_eligible_at: datetime | None
    cancellation_reason: str | None
    submitted_at: datetime | None = None
    approved_at: datetime | None = None
    expired_at: datetime | None = None
    expiry_reason: str | None = None
    defended_at: datetime | None = None
    closed_at: datetime | None = None
    close_reason: str | None = None
    cancelled_at: datetime | None = None
    appointments: list[ThesisAppointmentHistoryRead] = Field(default_factory=list)


class ThesisRead(BaseModel):
    id: str
    student_id: str
    student_person_id: str
    student_name: str
    student_email: str
    source_topic_id: str
    degree_id: str
    status: ThesisStatus
    title: str
    abstract: str
    modality: ThesisModality
    main_area_id: str
    main_area: ThesisAreaRead
    secondary_area_id: str | None
    secondary_area: ThesisAreaRead | None
    credits: int
    registrar_reference: str | None
    degrees: list[ThesisDegreeRead]
    supervisors: list[ThesisSupervisorRead]
    your_role: ThesisYourRoleRead | None = None
    agreement: ThesisAgreementRead | None
    visible_state: ThesisVisibleState
    registrar_confirmed_at: datetime | None = None
    registrar_rejection: ThesisRegistrarRejectionRead | None = None
    enrolment: ThesisEnrolmentRead | None = None
    committee: ThesisCommitteeRead | None = None
    defence: ThesisDefenceRead | None = None
    attempts: list[ThesisAttemptHistoryRead] = Field(default_factory=list)
    version: int
    created_at: datetime
    updated_at: datetime


class ThesisOverviewSupervisorRead(BaseModel):
    role: ThesisSupervisorRole
    display_name: str
    organisation: str | None


class ThesisOverviewCommitteeRead(BaseModel):
    status: CommitteeStatus
    member_count: int


class ThesisOverviewRead(BaseModel):
    id: str
    title: str
    owner_name: str
    owner_short_name: str
    student_name: str
    student_short_name: str
    student_email: str
    degree_codes: list[str]
    primary_degree_code: str | None
    status: ThesisStatus
    visible_state: ThesisVisibleState
    progress_visible: bool
    modality: ThesisModality
    your_role: ThesisSupervisorRole | None = None
    student_accepted_at: datetime | None = None
    approver_accepted_at: datetime | None = None
    call_kind: DefenceCallKind | None = None
    term_code: str | None = None
    term_name: str | None = None
    academic_year_code: str | None = None
    supervisors: list[ThesisOverviewSupervisorRead]
    committee: ThesisOverviewCommitteeRead | None
    defence: ThesisDefenceRead | None
    registrar_reference: str | None
    registrar_confirmed_at: datetime | None
    confidentiality_status: ConfidentialityStatus | None
    embargo_months: int | None
    exceptional_approval_version_id: str | None = None
    dossier_attempt_id: str | None = None
    access_log_version_id: str | None = None
    updated_at: datetime


class ThesisOverviewCallOptionRead(BaseModel):
    call_kind: DefenceCallKind
    term_code: str
    term_name: str
    academic_year_code: str


class ThesisOverviewList(BaseModel):
    items: list[ThesisOverviewRead]
    total: int
    limit: int
    offset: int
    degrees: list[str] = Field(default_factory=list)
    calls: list[ThesisOverviewCallOptionRead] = Field(default_factory=list)
    has_no_call: bool = False
