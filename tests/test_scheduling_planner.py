"""Pure CP-SAT planner constraints and diagnostics."""

from __future__ import annotations

from datetime import date, time

from backend.modules.scheduling.planner import (
    CpSatSchedulingPlanner,
    SchedulingPlanFixedAppointment,
    SchedulingPlanParameters,
    SchedulingPlanRequest,
    SchedulingPlanRoom,
    SchedulingPlanSlot,
    SchedulingPlanTarget,
)
from backend.shared.domain import SchedulingSolverStatus

DAY = date(2026, 11, 23)


def _parameters(
    *,
    k: int = 3,
    time_limit: int = 5,
    max_simultaneous: int | None = None,
) -> SchedulingPlanParameters:
    return SchedulingPlanParameters(
        policy_version="scheduling-policy-v1",
        consecutive_service_limit=k,
        solver_time_limit_seconds=time_limit,
        max_simultaneous_defences=max_simultaneous,
    )


def _slots(count: int) -> tuple[SchedulingPlanSlot, ...]:
    return tuple(
        SchedulingPlanSlot(
            id=f"s{index}",
            slot_date=DAY,
            start_time=time(9 + index),
            end_time=time(10 + index),
            ordinal=index,
        )
        for index in range(count)
    )


def _room(
    room_id: str = "r1",
    capacity: int = 1,
    ordinal: int = 0,
) -> tuple[SchedulingPlanRoom, ...]:
    return (
        SchedulingPlanRoom(
            id=room_id,
            code=room_id.upper(),
            capacity=capacity,
            ordinal=ordinal,
        ),
    )


def _target(
    attempt_id: str,
    *,
    committee: tuple[str, ...] = ("T1", "T2", "T3"),
    supervisors: tuple[str, ...] = (),
    existing_slot: str | None = None,
    existing_room: str | None = None,
) -> SchedulingPlanTarget:
    return SchedulingPlanTarget(
        attempt_id=attempt_id,
        thesis_id=f"thesis-{attempt_id}",
        committee_id=f"committee-{attempt_id}",
        committee_member_ids=committee,
        supervisor_teacher_ids=supervisors,
        existing_appointment_id=(
            f"appointment-{attempt_id}" if existing_slot is not None else None
        ),
        existing_slot_id=existing_slot,
        existing_room_id=existing_room,
    )


def test_planner_assigns_every_target_to_one_slot_and_room() -> None:
    result = CpSatSchedulingPlanner().plan(
        SchedulingPlanRequest(
            parameters=_parameters(),
            targets=(_target("a1"), _target("a2")),
            slots=_slots(2),
            rooms=_room(capacity=2),
        )
    )
    assert result.status is SchedulingSolverStatus.OPTIMAL
    assert len(result.assignments) == 2
    assert {assignment.attempt_id for assignment in result.assignments} == {"a1", "a2"}
    assert all(assignment.room_id == "r1" for assignment in result.assignments)
    assert all(assignment.changed is False for assignment in result.assignments)


def test_planner_respects_room_capacity_and_reports_infeasible() -> None:
    result = CpSatSchedulingPlanner().plan(
        SchedulingPlanRequest(
            parameters=_parameters(),
            targets=(_target("a1"), _target("a2")),
            slots=_slots(1),
            rooms=_room(capacity=1),
        )
    )
    assert result.status is SchedulingSolverStatus.INFEASIBLE
    assert result.assignments == ()
    assert len(result.diagnostics) == 2
    assert all(diagnostic.code == "SCHEDULING_INFEASIBLE" for diagnostic in result.diagnostics)


def test_planner_respects_teacher_conflicts_and_blackouts() -> None:
    result = CpSatSchedulingPlanner().plan(
        SchedulingPlanRequest(
            parameters=_parameters(),
            targets=(
                _target("a1", committee=("T1", "T2", "T3")),
                _target("a2", committee=("T1", "T4", "T5")),
            ),
            slots=_slots(2),
            rooms=_room(capacity=2),
        )
    )
    assert result.status is SchedulingSolverStatus.OPTIMAL
    by_attempt = {assignment.attempt_id: assignment for assignment in result.assignments}
    assert by_attempt["a1"].slot_id != by_attempt["a2"].slot_id

    blackout = CpSatSchedulingPlanner().plan(
        SchedulingPlanRequest(
            parameters=_parameters(),
            targets=(_target("a1"),),
            slots=_slots(1),
            rooms=_room(),
            blackouts=frozenset({("r1", "s0")}),
        )
    )
    assert blackout.status is SchedulingSolverStatus.INFEASIBLE


def test_planner_keeps_a_pinned_appointment_and_prefers_unchanged_provisional() -> None:
    fixed = SchedulingPlanFixedAppointment(
        appointment_id="fixed-1",
        attempt_id="pinned",
        slot_id="s0",
        slot_date=DAY,
        start_time=time(9),
        end_time=time(10),
        room_id="r1",
        committee_member_ids=("T9", "T10", "T11"),
        supervisor_teacher_ids=(),
        same_call=True,
    )
    result = CpSatSchedulingPlanner().plan(
        SchedulingPlanRequest(
            parameters=_parameters(),
            targets=(_target("a1", existing_slot="s0", existing_room="r1"),),
            slots=_slots(2),
            rooms=_room(),
            fixed_appointments=(fixed,),
        )
    )
    assert result.status is SchedulingSolverStatus.OPTIMAL
    assert result.assignments[0].slot_id == "s1"
    assert result.assignments[0].changed is True

    preserved = CpSatSchedulingPlanner().plan(
        SchedulingPlanRequest(
            parameters=_parameters(),
            targets=(_target("a1", existing_slot="s0", existing_room="r1"),),
            slots=_slots(2),
            rooms=_room(),
        )
    )
    assert preserved.status is SchedulingSolverStatus.OPTIMAL
    assert preserved.assignments[0].slot_id == "s0"
    assert preserved.assignments[0].changed is False


def test_planner_enforces_consecutive_service_limit() -> None:
    result = CpSatSchedulingPlanner().plan(
        SchedulingPlanRequest(
            parameters=_parameters(k=1),
            targets=(
                _target("a1", committee=("T1", "T2", "T3")),
                _target("a2", committee=("T1", "T4", "T5")),
            ),
            slots=_slots(2),
            rooms=_room(capacity=2),
        )
    )
    assert result.status is SchedulingSolverStatus.INFEASIBLE


def test_planner_respects_call_concurrency_cap() -> None:
    result = CpSatSchedulingPlanner().plan(
        SchedulingPlanRequest(
            parameters=_parameters(max_simultaneous=1),
            targets=(_target("a1"), _target("a2")),
            slots=_slots(1),
            rooms=(
                SchedulingPlanRoom(id="r1", code="R1", capacity=1, ordinal=0),
                SchedulingPlanRoom(id="r2", code="R2", capacity=1, ordinal=1),
            ),
        )
    )
    assert result.status is SchedulingSolverStatus.INFEASIBLE


def test_planner_counts_fixed_appointments_toward_k() -> None:
    fixed = SchedulingPlanFixedAppointment(
        appointment_id="fixed-1",
        attempt_id="pinned",
        slot_id="s0",
        slot_date=DAY,
        start_time=time(9),
        end_time=time(10),
        room_id="r1",
        committee_member_ids=("T1", "T8", "T9"),
        supervisor_teacher_ids=(),
        same_call=True,
    )
    result = CpSatSchedulingPlanner().plan(
        SchedulingPlanRequest(
            parameters=_parameters(k=1),
            targets=(_target("a1", committee=("T1", "T2", "T3")),),
            slots=_slots(2),
            rooms=_room(),
            fixed_appointments=(fixed,),
        )
    )
    assert result.status is SchedulingSolverStatus.INFEASIBLE
