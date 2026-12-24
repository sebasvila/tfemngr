"""API schemas for scheduling runs and defence appointments."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from pydantic import BaseModel, Field

from backend.modules.reference.schemas import DefenceCallList, RoomList
from backend.shared.domain import (
    DefenceAppointmentSource,
    DefenceAppointmentState,
    DefenceCalendarRoleKind,
    SchedulingRunScope,
    SchedulingRunStatus,
    SchedulingRunTrigger,
    SchedulingSolverStatus,
)
from backend.shared.text_limits import PARAGRAPH_MAX_CHARS


class SchedulingDiagnosticRead(BaseModel):
    code: str
    attempt_id: str | None
    thesis_id: str | None
    message: str
    blocking_rules: list[str]


class DefenceAppointmentRead(BaseModel):
    id: str
    attempt_id: str
    thesis_id: str
    thesis_title: str
    student_id: str
    student_name: str
    committee_id: str
    call_id: str
    slot_id: str
    slot_date: date
    start_time: time
    end_time: time
    room_id: str
    room_code: str
    room_name: str
    state: DefenceAppointmentState
    source: DefenceAppointmentSource
    pinned: bool
    run_id: str | None
    confirmed_by_user_id: str | None
    confirmed_at: datetime | None
    cancelled_by_user_id: str | None
    cancelled_at: datetime | None
    cancel_reason: str | None
    superseded_by_id: str | None
    version: int
    created_at: datetime
    updated_at: datetime


class DefenceAppointmentList(BaseModel):
    items: list[DefenceAppointmentRead]
    total: int
    limit: int
    offset: int


class SchedulingRunCreate(BaseModel):
    scope: SchedulingRunScope
    trigger: SchedulingRunTrigger
    attempt_id: str | None = None


class SchedulingRunConfirm(BaseModel):
    version: int = Field(ge=1)


class AppointmentConfirm(BaseModel):
    version: int = Field(ge=1)


class AppointmentMove(BaseModel):
    version: int = Field(ge=1)
    slot_id: str = Field(min_length=1, max_length=36)
    reason: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)


class AppointmentReschedule(BaseModel):
    version: int = Field(ge=1)
    slot_id: str = Field(min_length=1, max_length=36)
    reason: str = Field(min_length=1, max_length=PARAGRAPH_MAX_CHARS)


class AppointmentCancel(BaseModel):
    version: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=PARAGRAPH_MAX_CHARS)


class AppointmentTargetSlotRead(BaseModel):
    id: str
    call_id: str
    slot_date: date
    start_time: time
    end_time: time


class AppointmentTargetSlotList(BaseModel):
    items: list[AppointmentTargetSlotRead]
    total: int = 0
    limit: int = 100
    offset: int = 0


class SchedulingRunRead(BaseModel):
    id: str
    call_id: str
    term_id: str
    scope: SchedulingRunScope
    trigger: SchedulingRunTrigger
    status: SchedulingRunStatus
    solver_status: SchedulingSolverStatus | None
    policy_version: str
    parameters: dict[str, Any]
    target_count: int
    assigned_count: int
    created_count: int
    changed_count: int
    diagnostic_count: int
    diagnostics: list[SchedulingDiagnosticRead]
    appointments: list[DefenceAppointmentRead]
    requested_by_user_id: str | None
    error_code: str | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class MyDefenceAppointmentRead(BaseModel):
    id: str
    attempt_id: str
    thesis_id: str
    thesis_title: str
    student_name: str
    call_id: str
    call_name: str
    slot_id: str
    slot_date: date
    start_time: time
    end_time: time
    room_id: str
    room_code: str
    room_name: str
    committee_id: str
    state: DefenceAppointmentState
    version: int
    role_kind: DefenceCalendarRoleKind | None = None
    role: str | None = None
    is_past: bool = False


class MyDefenceAppointmentList(BaseModel):
    items: list[MyDefenceAppointmentRead]
    total: int
    limit: int
    offset: int


class SchedulingRunSummaryRead(BaseModel):
    id: str
    call_id: str
    term_id: str
    scope: SchedulingRunScope
    trigger: SchedulingRunTrigger
    status: SchedulingRunStatus
    solver_status: SchedulingSolverStatus | None
    policy_version: str
    target_count: int
    assigned_count: int
    created_count: int
    changed_count: int
    diagnostic_count: int
    requested_by_user_id: str | None
    error_code: str | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class SchedulingRunList(BaseModel):
    items: list[SchedulingRunSummaryRead]
    total: int
    limit: int
    offset: int


class SchedulingConsoleRead(BaseModel):
    calls: DefenceCallList
    rooms: RoomList
    default_call_id: str | None
    runs: SchedulingRunList
    appointments: DefenceAppointmentList
