"""Pure committee candidate generation and planner tests."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

from backend.modules.committees.planner import (
    CommitteePlanRequest,
    CommitteeTarget,
    DeterministicBacktrackingPlanner,
    PlannerTeacher,
    generate_candidates,
)


def _target(
    *,
    level: str = "UNDERGRADUATE",
    supervisors: frozenset[str] = frozenset(),
) -> CommitteeTarget:
    return CommitteeTarget(
        attempt_id="attempt-1",
        thesis_id="thesis-1",
        term_id="term-1",
        call_id="call-1",
        degree_level=level,
        degree_ids=frozenset({"degree-1"}),
        area_ids=frozenset({"area-main", "area-secondary"}),
        main_area_id="area-main",
        supervisor_teacher_ids=supervisors,
    )


def _teacher(
    teacher_id: str,
    *,
    areas: tuple[str, ...] = (),
    degrees: tuple[str, ...] = ("degree-1",),
    full_time: bool = True,
    availability: str = "1",
    service_count: int = 0,
    capacity: str = "2",
    last_served_at: datetime | None = None,
) -> PlannerTeacher:
    return PlannerTeacher(
        teacher_id=teacher_id,
        full_time=full_time,
        area_ids=frozenset(areas),
        degree_ids=frozenset(degrees),
        availability_factor=Decimal(availability),
        service_count=service_count,
        capacity_units=Decimal(capacity),
        last_served_at=last_served_at,
    )


def test_candidate_generation_applies_all_hard_constraints() -> None:
    target = _target(supervisors=frozenset({"supervisor"}))
    teachers = (
        _teacher("president", areas=("area-main",)),
        _teacher("first-vocal", areas=("area-secondary",)),
        _teacher("second-vocal", areas=("area-other",), degrees=()),
        _teacher("supervisor", areas=("area-main",)),
        _teacher("part-time", areas=("area-main",), full_time=False),
        _teacher("zero-availability", areas=("area-main",), availability="0"),
        _teacher("wrong-degree", areas=("area-main",), degrees=("degree-2",)),
        _teacher(
            "no-capacity",
            areas=("area-main",),
            capacity="0",
            degrees=("degree-1",),
        ),
        _teacher("shared-second-area", areas=("area-main",), degrees=()),
    )

    candidates = generate_candidates(target, teachers)

    assert {teacher.teacher_id for teacher in candidates.president} == {
        "president",
        "first-vocal",
    }
    assert {teacher.teacher_id for teacher in candidates.first_vocal} == {
        "president",
        "first-vocal",
    }
    assert {teacher.teacher_id for teacher in candidates.second_vocal} == {
        "second-vocal",
    }
    assert len(candidates.triples) == 2
    assert candidates.blocking_rules == ()


def test_second_vocal_rule_changes_for_master_theses() -> None:
    target = _target(level="MASTER")
    teachers = (
        _teacher("president", areas=("area-main",)),
        _teacher("first-vocal", areas=("area-secondary",)),
        _teacher("shared-second", areas=("area-main",)),
        _teacher("unshared-second", areas=("area-other",)),
    )

    candidates = generate_candidates(target, teachers)

    assert {teacher.teacher_id for teacher in candidates.second_vocal} == {
        "president",
        "first-vocal",
        "shared-second",
    }
    assert candidates.triples


def test_infeasible_target_reports_blocking_rules() -> None:
    target = _target()
    teachers = (
        _teacher("wrong-degree", areas=("area-main",), degrees=("degree-2",)),
        _teacher("no-area", areas=(), degrees=("degree-1",)),
    )

    candidates = generate_candidates(target, teachers)

    assert candidates.triples == ()
    assert "PRESIDENT_UNAVAILABLE" in candidates.blocking_rules
    assert "FIRST_VOCAL_UNAVAILABLE" in candidates.blocking_rules


def test_planner_prefers_lower_weighted_load_and_is_deterministic() -> None:
    target = _target()
    teachers = (
        _teacher(
            "president-busy",
            areas=("area-main",),
            service_count=4,
        ),
        _teacher("president-free", areas=("area-main",)),
        _teacher("first-busy", areas=("area-secondary",), service_count=2),
        _teacher("first-free", areas=("area-secondary",)),
        _teacher("second-free", areas=("area-other",), degrees=()),
    )
    request = CommitteePlanRequest(
        policy_version="committee-policy-v1",
        targets=(target,),
        teachers=teachers,
    )
    planner = DeterministicBacktrackingPlanner()

    first = planner.plan(request)
    second = planner.plan(request)

    assert first == second
    assert len(first.assignments) == 1
    teacher_ids = {member.teacher_id for member in first.assignments[0].members}
    assert teacher_ids == {"president-free", "first-free", "second-free"}
    traces = [member.rule_trace for member in first.assignments[0].members]
    assert all(trace["full_time"] is True for trace in traces)
    assert any(trace["degree"] is True for trace in traces)
    assert any(trace["main_area"] is True for trace in traces)


def test_planner_returns_diagnostic_for_infeasible_target() -> None:
    request = CommitteePlanRequest(
        policy_version="committee-policy-v1",
        targets=(_target(),),
        teachers=(
            _teacher(
                "wrong-degree",
                areas=("area-main",),
                degrees=("degree-2",),
            ),
        ),
    )

    result = DeterministicBacktrackingPlanner().plan(request)

    assert result.assignments == ()
    assert len(result.diagnostics) == 1
    assert result.diagnostics[0].code == "COMMITTEE_INFEASIBLE"
    assert result.diagnostics[0].blocking_rules


def test_planner_uses_recency_as_a_tie_break() -> None:
    target = _target()
    old = datetime(2025, 1, 1, tzinfo=UTC)
    recent = datetime(2026, 1, 1, tzinfo=UTC)
    request = CommitteePlanRequest(
        policy_version="committee-policy-v1",
        targets=(target,),
        teachers=(
            _teacher("president-old", areas=("area-main",), last_served_at=old),
            _teacher(
                "president-recent",
                areas=("area-main",),
                last_served_at=recent,
            ),
            _teacher("first", areas=("area-secondary",)),
            _teacher("second", areas=("area-other",), degrees=()),
        ),
    )

    result = DeterministicBacktrackingPlanner().plan(request)

    assert result.assignments
    assert "president-old" in {member.teacher_id for member in result.assignments[0].members}


def test_triple_limit_bounds_candidate_materialisation() -> None:
    target = _target()
    teachers = tuple(
        _teacher(f"teacher-{index}", areas=("area-main",)) for index in range(20)
    ) + tuple(_teacher(f"second-{index}", areas=("area-other",), degrees=()) for index in range(10))

    bounded = generate_candidates(target, teachers, limit=5)

    assert len(bounded.triples) == 5
    assert bounded.blocking_rules == ()


def test_planner_reports_search_statistics() -> None:
    target = _target()
    request = CommitteePlanRequest(
        policy_version="committee-policy-v1",
        targets=(target, replace(target, attempt_id="attempt-2", thesis_id="thesis-2")),
        teachers=(
            _teacher("president", areas=("area-main",)),
            _teacher("first", areas=("area-secondary",)),
            _teacher("second", areas=("area-other",), degrees=()),
        ),
        node_budget=100,
    )

    result = DeterministicBacktrackingPlanner().plan(request)

    assert result.nodes_visited >= 1
    assert result.budget_exhausted is False
    assert result.candidate_count > 0
