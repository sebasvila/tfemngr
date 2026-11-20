"""OR-Tools CP-SAT scheduling planner.

The planner is pure: it receives a frozen request, builds a complete model,
and returns assignments or diagnostics. Database loading, persistence, audit,
and notifications belong to the execution layer.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import date
from datetime import time as clock_time
from typing import Any, Protocol

from backend.modules.scheduling.policy import (
    SCHEDULING_OBJECTIVE_STAGES,
    SCHEDULING_RELATIVE_GAP_LIMIT,
    SCHEDULING_SOLVER_SEED,
    SCHEDULING_SOLVER_WORKERS,
)
from backend.shared.domain import SchedulingSolverStatus

try:
    import ortools
    from ortools.sat.python import cp_model as _cp_model
except ImportError as exc:  # pragma: no cover - deployment guard
    raise RuntimeError(
        "OR-Tools CP-SAT is required for scheduling; install the ortools package."
    ) from exc

cp_model: Any = _cp_model


class SchedulingPlannerError(RuntimeError):
    """A deployment or model error that cannot produce a plan."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def solver_version() -> str:
    return str(getattr(ortools, "__version__", "unknown"))


def require_solver_available() -> None:
    """Raise a clear deployment error when CP-SAT is unusable."""

    try:
        cp_model.CpModel()
    except Exception as exc:  # pragma: no cover - deployment guard
        raise SchedulingPlannerError(
            "SOLVER_UNAVAILABLE",
            "OR-Tools CP-SAT is not usable in this runtime.",
        ) from exc


@dataclass(frozen=True)
class SchedulingPlanTarget:
    attempt_id: str
    thesis_id: str
    committee_id: str
    committee_member_ids: tuple[str, ...]
    supervisor_teacher_ids: tuple[str, ...]
    existing_appointment_id: str | None = None
    existing_slot_id: str | None = None
    existing_room_id: str | None = None


@dataclass(frozen=True)
class SchedulingPlanSlot:
    id: str
    slot_date: date
    start_time: clock_time
    end_time: clock_time
    ordinal: int


@dataclass(frozen=True)
class SchedulingPlanRoom:
    id: str
    code: str
    capacity: int
    ordinal: int
    version: int = 0
    status: str = "ACTIVE"


@dataclass(frozen=True)
class SchedulingPlanFixedAppointment:
    appointment_id: str
    attempt_id: str
    slot_id: str | None
    slot_date: date
    start_time: clock_time
    end_time: clock_time
    room_id: str
    committee_member_ids: tuple[str, ...]
    supervisor_teacher_ids: tuple[str, ...]
    same_call: bool


@dataclass(frozen=True)
class SchedulingPlanParameters:
    policy_version: str
    consecutive_service_limit: int
    solver_time_limit_seconds: int
    max_simultaneous_defences: int | None
    seed: int = SCHEDULING_SOLVER_SEED
    workers: int = SCHEDULING_SOLVER_WORKERS
    relative_gap_limit: float = SCHEDULING_RELATIVE_GAP_LIMIT
    objective_stages: tuple[str, ...] = SCHEDULING_OBJECTIVE_STAGES


@dataclass(frozen=True)
class SchedulingPlanRequest:
    parameters: SchedulingPlanParameters
    targets: tuple[SchedulingPlanTarget, ...]
    slots: tuple[SchedulingPlanSlot, ...]
    rooms: tuple[SchedulingPlanRoom, ...]
    blackouts: frozenset[tuple[str, str]] = field(default_factory=frozenset)
    fixed_appointments: tuple[SchedulingPlanFixedAppointment, ...] = ()


@dataclass(frozen=True)
class SchedulingPlanAssignment:
    attempt_id: str
    slot_id: str
    room_id: str
    changed: bool


@dataclass(frozen=True)
class SchedulingPlanDiagnostic:
    code: str
    attempt_id: str | None
    thesis_id: str | None
    message: str
    blocking_rules: tuple[str, ...]


@dataclass(frozen=True)
class SchedulingPlanResult:
    status: SchedulingSolverStatus
    assignments: tuple[SchedulingPlanAssignment, ...]
    diagnostics: tuple[SchedulingPlanDiagnostic, ...]
    objective_value: int | None
    solver_name: str
    solver_version: str
    solve_seconds: float
    stage_objectives: dict[str, int]


class SchedulingPlanner(Protocol):
    def plan(self, request: SchedulingPlanRequest) -> SchedulingPlanResult: ...


def _overlaps(
    *,
    slot_date: date,
    start_time: clock_time,
    end_time: clock_time,
    fixed: SchedulingPlanFixedAppointment,
) -> bool:
    return (
        slot_date == fixed.slot_date and start_time < fixed.end_time and fixed.start_time < end_time
    )


class CpSatSchedulingPlanner:
    """Deterministic CP-SAT implementation with sequential objective stages."""

    solver_name = "OR-Tools CP-SAT"

    def plan(self, request: SchedulingPlanRequest) -> SchedulingPlanResult:
        if not request.targets:
            raise SchedulingPlannerError("MODEL_INVALID", "A scheduling plan needs targets.")
        if not request.slots:
            raise SchedulingPlannerError("MODEL_INVALID", "A scheduling plan needs slots.")
        if not request.rooms:
            raise SchedulingPlannerError("MODEL_INVALID", "A scheduling plan needs rooms.")

        started = time.monotonic()
        parameters = request.parameters
        targets = request.targets
        slots = {slot.id: slot for slot in sorted(request.slots, key=lambda item: item.ordinal)}
        rooms = {room.id: room for room in sorted(request.rooms, key=lambda item: item.ordinal)}
        slot_index = {slot_id: index for index, slot_id in enumerate(slots)}
        room_index = {room_id: index for index, room_id in enumerate(rooms)}
        room_by_index = list(rooms.values())
        slot_by_index = list(slots.values())

        fixed_room_count: dict[tuple[int, int], int] = {}
        fixed_call_count: dict[int, int] = {}
        fixed_teacher_count: dict[tuple[int, str], int] = {}
        fixed_k_count: dict[tuple[int, str], int] = {}
        fixed_rooms = set()
        for fixed in request.fixed_appointments:
            fixed_rooms.add(fixed.room_id)
            room_pos = room_index.get(fixed.room_id)
            for slot in request.slots:
                if not _overlaps(
                    slot_date=slot.slot_date,
                    start_time=slot.start_time,
                    end_time=slot.end_time,
                    fixed=fixed,
                ):
                    continue
                pos = slot_index[slot.id]
                if room_pos is not None:
                    fixed_room_count[(pos, room_pos)] = fixed_room_count.get((pos, room_pos), 0) + 1
                if fixed.same_call:
                    fixed_call_count[pos] = fixed_call_count.get(pos, 0) + 1
                for teacher_id in (
                    *fixed.committee_member_ids,
                    *fixed.supervisor_teacher_ids,
                ):
                    teacher_key = (pos, teacher_id)
                    fixed_teacher_count[teacher_key] = fixed_teacher_count.get(teacher_key, 0) + 1
                if fixed.same_call and fixed.slot_id == slot.id:
                    for teacher_id in fixed.committee_member_ids:
                        teacher_key = (pos, teacher_id)
                        fixed_k_count[teacher_key] = fixed_k_count.get(teacher_key, 0) + 1

        model = cp_model.CpModel()
        decision: dict[tuple[int, int, int], Any] = {}
        for target_pos, _target in enumerate(targets):
            vars_for_target: list[Any] = []
            for slot_pos, slot in enumerate(slot_by_index):
                for room_pos, room in enumerate(room_by_index):
                    if (room.id, slot.id) in request.blackouts:
                        continue
                    decision_key = (target_pos, slot_pos, room_pos)
                    variable = model.NewBoolVar(f"x_{target_pos}_{slot_pos}_{room_pos}")
                    decision[decision_key] = variable
                    vars_for_target.append(variable)
            if not vars_for_target:
                return self._infeasible(
                    request,
                    started,
                    "NO_ROOM_SLOT",
                    "No slot and room pair is usable for the target.",
                )
            model.Add(sum(vars_for_target) == 1)

        for slot_pos in range(len(slot_by_index)):
            for room_pos, room in enumerate(room_by_index):
                fixed_count = fixed_room_count.get((slot_pos, room_pos), 0)
                model.Add(
                    sum(
                        decision[(target_pos, slot_pos, room_pos)]
                        for target_pos in range(len(targets))
                        if (target_pos, slot_pos, room_pos) in decision
                    )
                    + fixed_count
                    <= room.capacity
                )
            if parameters.max_simultaneous_defences is not None:
                fixed_count = fixed_call_count.get(slot_pos, 0)
                model.Add(
                    sum(
                        variable
                        for (target_pos, pos, _room_pos), variable in decision.items()
                        if pos == slot_pos
                    )
                    + fixed_count
                    <= parameters.max_simultaneous_defences
                )

        teacher_targets: dict[str, list[int]] = {}
        for target_pos, target in enumerate(targets):
            for teacher_id in (
                *target.committee_member_ids,
                *target.supervisor_teacher_ids,
            ):
                teacher_targets.setdefault(teacher_id, []).append(target_pos)
        for teacher_id, target_positions in teacher_targets.items():
            for slot_pos in range(len(slot_by_index)):
                model.Add(
                    sum(
                        decision[(target_pos, slot_pos, room_pos)]
                        for target_pos in target_positions
                        for room_pos in range(len(room_by_index))
                        if (target_pos, slot_pos, room_pos) in decision
                    )
                    + fixed_teacher_count.get((slot_pos, teacher_id), 0)
                    <= 1
                )

        k_limit = parameters.consecutive_service_limit
        slots_by_date: dict[date, list[int]] = {}
        for slot_pos, slot in enumerate(slot_by_index):
            slots_by_date.setdefault(slot.slot_date, []).append(slot_pos)
        k_teachers = set(teacher_targets)
        k_teachers.update(
            teacher_id
            for fixed_appointment in request.fixed_appointments
            if fixed_appointment.same_call
            for teacher_id in fixed_appointment.committee_member_ids
        )
        for teacher_id in k_teachers:
            committee_targets = [
                target_pos
                for target_pos in teacher_targets.get(teacher_id, [])
                if teacher_id in targets[target_pos].committee_member_ids
            ]
            for date_slots in slots_by_date.values():
                for window_start in range(0, max(0, len(date_slots) - k_limit)):
                    window = date_slots[window_start : window_start + k_limit + 1]
                    model.Add(
                        sum(
                            decision[(target_pos, slot_pos, room_pos)]
                            for target_pos in committee_targets
                            for slot_pos in window
                            for room_pos in range(len(room_by_index))
                            if (target_pos, slot_pos, room_pos) in decision
                        )
                        + sum(fixed_k_count.get((slot_pos, teacher_id), 0) for slot_pos in window)
                        <= k_limit
                    )

        changed_terms: list[Any] = []
        for target_pos, target in enumerate(targets):
            if target.existing_slot_id is None or target.existing_room_id is None:
                changed_terms.append(0)
                continue
            existing_slot_pos = slot_index.get(target.existing_slot_id)
            existing_room_pos = room_index.get(target.existing_room_id)
            existing_var = (
                decision.get((target_pos, existing_slot_pos, existing_room_pos))
                if existing_slot_pos is not None and existing_room_pos is not None
                else None
            )
            if existing_var is None:
                changed_terms.append(1)
                continue
            unchanged = model.NewBoolVar(f"unchanged_{target_pos}")
            changed = model.NewBoolVar(f"changed_{target_pos}")
            model.Add(unchanged == existing_var)
            model.Add(changed + unchanged == 1)
            changed_terms.append(changed)

        room_used = [
            model.NewBoolVar(f"room_used_{room_pos}") for room_pos in range(len(room_by_index))
        ]
        for room_pos, room in enumerate(room_by_index):
            if room.id in fixed_rooms:
                model.Add(room_used[room_pos] == 1)
            for target_pos in range(len(targets)):
                for slot_pos in range(len(slot_by_index)):
                    variable = decision.get((target_pos, slot_pos, room_pos))
                    if variable is not None:
                        model.Add(variable <= room_used[room_pos])

        occupied: dict[tuple[int, int], Any] = {}
        for room_pos in range(len(room_by_index)):
            for slot_pos in range(len(slot_by_index)):
                variable = model.NewBoolVar(f"occupied_{room_pos}_{slot_pos}")
                occupied[(room_pos, slot_pos)] = variable
                room_assignments = [
                    decision[(target_pos, slot_pos, room_pos)]
                    for target_pos in range(len(targets))
                    if (target_pos, slot_pos, room_pos) in decision
                ]
                for assignment in room_assignments:
                    model.Add(variable >= assignment)
                fixed_count = fixed_room_count.get((slot_pos, room_pos), 0)
                if fixed_count:
                    model.Add(variable == 1)
                else:
                    model.Add(variable <= (sum(room_assignments) if room_assignments else 0))

        gap_terms: list[cp_model.LinearExpr] = []
        for room_pos in range(len(room_by_index)):
            for date_slots in slots_by_date.values():
                ordered = date_slots
                if len(ordered) < 3:
                    continue
                before: dict[int, Any] = {}
                after: dict[int, Any] = {}
                for index, slot_pos in enumerate(ordered):
                    if index > 0:
                        prior = [occupied[(room_pos, ordered[pos])] for pos in range(index)]
                        variable = model.NewBoolVar(f"before_{room_pos}_{slot_pos}")
                        for item in prior:
                            model.Add(variable >= item)
                        model.Add(variable <= sum(prior))
                        before[index] = variable
                    if index < len(ordered) - 1:
                        forthcoming = [
                            occupied[(room_pos, ordered[pos])]
                            for pos in range(index + 1, len(ordered))
                        ]
                        variable = model.NewBoolVar(f"after_{room_pos}_{slot_pos}")
                        for item in forthcoming:
                            model.Add(variable >= item)
                        model.Add(variable <= sum(forthcoming))
                        after[index] = variable
                for index in range(1, len(ordered) - 1):
                    slot_pos = ordered[index]
                    gap = model.NewBoolVar(f"gap_{room_pos}_{slot_pos}")
                    model.Add(gap <= before[index])
                    model.Add(gap <= after[index])
                    model.Add(gap <= 1 - occupied[(room_pos, slot_pos)])
                    model.Add(
                        gap >= before[index] + after[index] - occupied[(room_pos, slot_pos)] - 1
                    )
                    gap_terms.append(gap)

        objectives: dict[str, Any] = {
            "CHANGED_APPOINTMENTS": sum(changed_terms),
            "DISTINCT_ROOMS": sum(room_used),
            "GAPS": sum(gap_terms),
            "EARLIER_SLOTS": sum(
                slot_by_index[slot_pos].ordinal * variable
                for (target_pos, slot_pos, room_pos), variable in decision.items()
            ),
            "STABLE_TIE_BREAK": sum(
                (target_pos + 1)
                * (
                    slot_by_index[slot_pos].ordinal * len(room_by_index)
                    + room_by_index[room_pos].ordinal
                )
                * variable
                for (target_pos, slot_pos, room_pos), variable in decision.items()
            ),
        }

        self._add_greedy_hint(
            model,
            request=request,
            decision=decision,
            slot_by_index=slot_by_index,
            room_by_index=room_by_index,
            slot_index=slot_index,
            fixed_room_count=fixed_room_count,
            fixed_call_count=fixed_call_count,
            fixed_teacher_count=fixed_teacher_count,
        )

        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = parameters.workers
        solver.parameters.random_seed = parameters.seed
        solver.parameters.relative_gap_limit = parameters.relative_gap_limit
        stage_objectives: dict[str, int] = {}
        best_assignments: tuple[SchedulingPlanAssignment, ...] | None = None
        final_value: int | None = None
        all_optimal = True
        stage_names = [stage for stage in parameters.objective_stages if stage in objectives]
        if not stage_names:
            stage_names = list(SCHEDULING_OBJECTIVE_STAGES)

        for stage_name in stage_names:
            remaining = parameters.solver_time_limit_seconds - (time.monotonic() - started)
            if remaining <= 0.1:
                all_optimal = False
                break
            expression = objectives[stage_name]
            model.Minimize(expression)
            solver.parameters.max_time_in_seconds = remaining
            status = solver.Solve(model)
            if status == cp_model.MODEL_INVALID:  # pragma: no cover - guarded
                raise SchedulingPlannerError("MODEL_INVALID", "CP-SAT rejected the model.")
            if status == cp_model.INFEASIBLE:
                if best_assignments is None:
                    return self._infeasible(
                        request,
                        started,
                        "SCHEDULING_INFEASIBLE",
                        "The call has no complete plan under the hard constraints.",
                    )
                all_optimal = False
                break
            if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                if best_assignments is None:
                    return self._unknown(request, started)
                all_optimal = False
                break
            value = int(round(solver.ObjectiveValue()))
            stage_objectives[stage_name] = value
            final_value = value
            if status != cp_model.OPTIMAL:
                all_optimal = False
            plan_assignments = self._assignments(
                solver,
                decision,
                request,
                target_positions=range(len(targets)),
                slot_by_index=slot_by_index,
                room_by_index=room_by_index,
            )
            if plan_assignments is None:
                raise SchedulingPlannerError(
                    "MODEL_INVALID",
                    "CP-SAT returned an incomplete assignment.",
                )
            best_assignments = plan_assignments
            model.Add(expression <= value)

        if best_assignments is None:
            return self._unknown(request, started)
        return SchedulingPlanResult(
            status=(
                SchedulingSolverStatus.OPTIMAL if all_optimal else SchedulingSolverStatus.FEASIBLE
            ),
            assignments=best_assignments,
            diagnostics=(),
            objective_value=final_value,
            solver_name=self.solver_name,
            solver_version=solver_version(),
            solve_seconds=round(time.monotonic() - started, 3),
            stage_objectives=stage_objectives,
        )

    @staticmethod
    def _add_greedy_hint(
        model: Any,
        *,
        request: SchedulingPlanRequest,
        decision: dict[tuple[int, int, int], Any],
        slot_by_index: list[SchedulingPlanSlot],
        room_by_index: list[SchedulingPlanRoom],
        slot_index: dict[str, int],
        fixed_room_count: dict[tuple[int, int], int],
        fixed_call_count: dict[int, int],
        fixed_teacher_count: dict[tuple[int, str], int],
    ) -> None:
        """Seed CP-SAT with a deterministic greedy plan when one exists."""

        k_limit = request.parameters.consecutive_service_limit
        room_used = dict(fixed_room_count)
        call_used = dict(fixed_call_count)
        teacher_busy = {key for key, count in fixed_teacher_count.items() if count > 0}
        fixed_k_slots: dict[tuple[date, str], set[int]] = {}
        for fixed in request.fixed_appointments:
            if not fixed.same_call or fixed.slot_id is None:
                continue
            slot_pos = slot_index.get(fixed.slot_id)
            if slot_pos is None:
                continue
            slot_date = slot_by_index[slot_pos].slot_date
            for teacher_id in fixed.committee_member_ids:
                fixed_k_slots.setdefault((slot_date, teacher_id), set()).add(slot_pos)

        date_slots: dict[date, list[int]] = {}
        for slot_pos, slot in enumerate(slot_by_index):
            date_slots.setdefault(slot.slot_date, []).append(slot_pos)

        chosen: dict[int, tuple[int, int]] = {}
        assigned_k_slots: dict[tuple[date, str], set[int]] = {}
        for target_pos, target in enumerate(request.targets):
            selected: tuple[int, int] | None = None
            for slot_pos, slot in enumerate(slot_by_index):
                for room_pos, room in enumerate(room_by_index):
                    if (room.id, slot.id) in request.blackouts:
                        continue
                    if room_used.get((slot_pos, room_pos), 0) + 1 > room.capacity:
                        continue
                    if (
                        request.parameters.max_simultaneous_defences is not None
                        and call_used.get(slot_pos, 0) + 1
                        > request.parameters.max_simultaneous_defences
                    ):
                        continue
                    teachers = {
                        *target.committee_member_ids,
                        *target.supervisor_teacher_ids,
                    }
                    if any((slot_pos, teacher_id) in teacher_busy for teacher_id in teachers):
                        continue
                    valid_k = True
                    local_slots = date_slots[slot.slot_date]
                    local_index = local_slots.index(slot_pos)
                    for teacher_id in target.committee_member_ids:
                        occupied = fixed_k_slots.get(
                            (slot.slot_date, teacher_id), set()
                        ) | assigned_k_slots.get(
                            (slot.slot_date, teacher_id),
                            set(),
                        )
                        for window_start in range(
                            max(0, local_index - k_limit),
                            local_index + 1,
                        ):
                            window = local_slots[window_start : window_start + k_limit + 1]
                            count = sum(1 for item in occupied if item in window)
                            if count + 1 > k_limit:
                                valid_k = False
                                break
                        if not valid_k:
                            break
                    if valid_k:
                        selected = (slot_pos, room_pos)
                        break
                if selected is not None:
                    break
            if selected is None:
                return
            slot_pos, room_pos = selected
            chosen[target_pos] = selected
            room_used[(slot_pos, room_pos)] = room_used.get((slot_pos, room_pos), 0) + 1
            call_used[slot_pos] = call_used.get(slot_pos, 0) + 1
            slot = slot_by_index[slot_pos]
            for teacher_id in {
                *target.committee_member_ids,
                *target.supervisor_teacher_ids,
            }:
                teacher_busy.add((slot_pos, teacher_id))
            for teacher_id in target.committee_member_ids:
                assigned_k_slots.setdefault(
                    (slot.slot_date, teacher_id),
                    set(),
                ).add(slot_pos)

        for target_pos in range(len(request.targets)):
            selected = chosen[target_pos]
            for slot_pos in range(len(slot_by_index)):
                for room_pos in range(len(room_by_index)):
                    variable = decision.get((target_pos, slot_pos, room_pos))
                    if variable is not None:
                        model.AddHint(
                            variable,
                            1 if selected == (slot_pos, room_pos) else 0,
                        )

    @staticmethod
    def _assignments(
        solver: cp_model.CpSolver,
        decision: dict[tuple[int, int, int], cp_model.IntVar],
        request: SchedulingPlanRequest,
        *,
        target_positions: range,
        slot_by_index: list[SchedulingPlanSlot],
        room_by_index: list[SchedulingPlanRoom],
    ) -> tuple[SchedulingPlanAssignment, ...] | None:
        assignments: list[SchedulingPlanAssignment] = []
        for target_pos in target_positions:
            selected = [
                (slot_pos, room_pos)
                for (position, slot_pos, room_pos), variable in decision.items()
                if position == target_pos and solver.Value(variable) == 1
            ]
            if len(selected) != 1:
                return None
            slot_pos, room_pos = selected[0]
            target = request.targets[target_pos]
            assignments.append(
                SchedulingPlanAssignment(
                    attempt_id=target.attempt_id,
                    slot_id=slot_by_index[slot_pos].id,
                    room_id=room_by_index[room_pos].id,
                    changed=(
                        target.existing_appointment_id is not None
                        and (
                            target.existing_slot_id != slot_by_index[slot_pos].id
                            or target.existing_room_id != room_by_index[room_pos].id
                        )
                    ),
                )
            )
        return tuple(assignments)

    @staticmethod
    def _infeasible(
        request: SchedulingPlanRequest,
        started: float,
        code: str,
        message: str,
    ) -> SchedulingPlanResult:
        return SchedulingPlanResult(
            status=SchedulingSolverStatus.INFEASIBLE,
            assignments=(),
            diagnostics=tuple(
                SchedulingPlanDiagnostic(
                    code=code,
                    attempt_id=target.attempt_id,
                    thesis_id=target.thesis_id,
                    message=message,
                    blocking_rules=("RESOURCE_CONFLICT",),
                )
                for target in request.targets
            ),
            objective_value=None,
            solver_name=CpSatSchedulingPlanner.solver_name,
            solver_version=solver_version(),
            solve_seconds=round(time.monotonic() - started, 3),
            stage_objectives={},
        )

    @staticmethod
    def _unknown(
        request: SchedulingPlanRequest,
        started: float,
    ) -> SchedulingPlanResult:
        return SchedulingPlanResult(
            status=SchedulingSolverStatus.UNKNOWN,
            assignments=(),
            diagnostics=tuple(
                SchedulingPlanDiagnostic(
                    code="SOLVER_UNKNOWN",
                    attempt_id=target.attempt_id,
                    thesis_id=target.thesis_id,
                    message="The time limit expired without a complete plan.",
                    blocking_rules=("SOLVER_UNKNOWN",),
                )
                for target in request.targets
            ),
            objective_value=None,
            solver_name=CpSatSchedulingPlanner.solver_name,
            solver_version=solver_version(),
            solve_seconds=round(time.monotonic() - started, 3),
            stage_objectives={},
        )
