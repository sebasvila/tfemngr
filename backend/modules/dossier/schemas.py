"""API schemas for P3.4 dossier and sensitive-access-log surfaces."""

from __future__ import annotations

from datetime import date, datetime, time

from pydantic import BaseModel, Field

from backend.modules.submissions.schemas import SubmissionVersionRead
from backend.shared.domain import (
    CommitteeMemberRole,
    DefenceAppointmentState,
    DefenceCallKind,
    DegreeLevel,
    SubmissionAccessKind,
    SubmissionAccessRoleScope,
    SubmissionFileKind,
    SubmissionVersionStatus,
)


class DossierPrivateNoticeRead(BaseModel):
    content: str
    frozen_at: datetime


class DossierCommitteeMemberRead(BaseModel):
    teacher_id: str
    display_name: str
    role: CommitteeMemberRole


class DossierCommitteeRead(BaseModel):
    id: str
    members: list[DossierCommitteeMemberRead] = Field(default_factory=list)


class DossierAppointmentRead(BaseModel):
    id: str
    state: DefenceAppointmentState
    slot_id: str
    slot_date: date
    start_time: time
    end_time: time
    room_id: str
    room_code: str
    room_name: str
    confirmed_at: datetime | None


class DossierRead(BaseModel):
    attempt_id: str
    thesis_id: str
    thesis_title: str
    student_id: str
    student_display_name: str
    primary_degree_code: str
    degree_level: DegreeLevel
    credits: int
    call_id: str
    call_code: str
    call_name: str
    call_kind: DefenceCallKind
    submission_deadline: datetime
    term_id: str
    term_code: str
    term_name: str
    submission_id: str
    version: SubmissionVersionRead
    private_notice: DossierPrivateNoticeRead | None
    committee: DossierCommitteeRead
    appointment: DossierAppointmentRead | None


class SubmissionAccessLogRead(BaseModel):
    id: str
    occurred_at: datetime
    actor_user_id: str | None
    actor_display_name: str | None
    access_kind: SubmissionAccessKind
    role_scope: SubmissionAccessRoleScope
    version_status: SubmissionVersionStatus
    file_object_id: str | None
    file_kind: SubmissionFileKind | None
    original_filename: str | None
    display_filename: str | None
    access_grant_id: str | None
    request_id: str | None
    ip_address: str | None


class SubmissionAccessLogList(BaseModel):
    items: list[SubmissionAccessLogRead]
    total: int
    limit: int
    offset: int
