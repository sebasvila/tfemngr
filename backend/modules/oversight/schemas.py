"""Read models for the committee and defence oversight view."""

from __future__ import annotations

from datetime import date, datetime, time
from enum import StrEnum

from pydantic import BaseModel

from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeReplacementMode,
    CommitteeReplacementScope,
    CommitteeReplacementStatus,
    CommitteeStatus,
    DefenceAppointmentSource,
    DefenceAppointmentState,
    DefenceCallKind,
    ThesisVisibleState,
)


class CommitteeDefenceFilter(StrEnum):
    ANY = "ANY"
    ASSIGNED = "ASSIGNED"
    NONE = "NONE"


class CommitteeDefenceAppointmentFilter(StrEnum):
    ANY = "ANY"
    CONFIRMED = "CONFIRMED"
    PROVISIONAL = "PROVISIONAL"
    CANCELLED = "CANCELLED"
    NONE = "NONE"


class CommitteeDefenceMemberRead(BaseModel):
    role: CommitteeMemberRole
    teacher_id: str
    display_name: str
    short_name: str


class CommitteeDefenceCommitteeRead(BaseModel):
    id: str
    status: CommitteeStatus
    created_at: datetime
    reused_from_committee_id: str | None = None
    superseded_by_id: str | None = None
    members: list[CommitteeDefenceMemberRead]


class CommitteeDefenceAppointmentRead(BaseModel):
    id: str
    state: DefenceAppointmentState
    source: DefenceAppointmentSource
    slot_date: date
    start_time: time
    end_time: time
    room_code: str
    room_name: str
    call_code: str
    call_name: str
    confirmed_at: datetime | None = None
    cancelled_at: datetime | None = None
    cancel_reason: str | None = None
    superseded_by_id: str | None = None
    created_at: datetime


class CommitteeDefenceRowRead(BaseModel):
    thesis_id: str
    title: str
    visible_state: ThesisVisibleState
    student_name: str
    student_short_name: str
    degree_id: str
    primary_degree_code: str | None = None
    call_id: str
    call_kind: DefenceCallKind
    term_code: str
    term_name: str
    academic_year_code: str
    committee: CommitteeDefenceCommitteeRead | None = None
    appointment: CommitteeDefenceAppointmentRead | None = None


class CommitteeDefenceDegreeOptionRead(BaseModel):
    degree_id: str
    code: str


class CommitteeDefenceCallOptionRead(BaseModel):
    call_id: str
    call_kind: DefenceCallKind
    term_code: str
    term_name: str
    academic_year_code: str


class CommitteeDefenceSummaryRead(BaseModel):
    enrolled: int
    committee_assigned: int
    defence_scheduled: int
    needs_attention: int


class CommitteeDefenceListRead(BaseModel):
    items: list[CommitteeDefenceRowRead]
    total: int
    limit: int
    offset: int
    summary: CommitteeDefenceSummaryRead
    degrees: list[CommitteeDefenceDegreeOptionRead]
    calls: list[CommitteeDefenceCallOptionRead]


class CommitteeDefenceReplacementRead(BaseModel):
    id: str
    created_at: datetime
    status: CommitteeReplacementStatus
    mode: CommitteeReplacementMode
    scope: CommitteeReplacementScope
    old_committee_id: str
    new_committee_id: str | None = None
    replaced_member_role: CommitteeMemberRole | None = None
    replaced_member_name: str | None = None
    requested_teacher_name: str | None = None
    reason: str


class CommitteeDefenceHistoryRead(BaseModel):
    thesis_id: str
    title: str
    student_name: str
    student_short_name: str
    degree_id: str
    primary_degree_code: str | None = None
    call_id: str
    call_kind: DefenceCallKind
    term_code: str
    term_name: str
    academic_year_code: str
    committees: list[CommitteeDefenceCommitteeRead]
    replacements: list[CommitteeDefenceReplacementRead]
    appointments: list[CommitteeDefenceAppointmentRead]
