"""Pure committee candidate generation and deterministic planning."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from itertools import product
from typing import Any, Protocol

from backend.shared.domain import CommitteeMemberRole, DegreeLevel

_MIN_SERVICE_AT = datetime.min.replace(tzinfo=UTC)
_DEFAULT_NODE_BUDGET = 50_000


@dataclass(frozen=True)
class CommitteeTarget:
    """One attempt that needs a committee."""

    attempt_id: str
    thesis_id: str
    term_id: str
    call_id: str
    degree_level: str
    degree_ids: frozenset[str]
    area_ids: frozenset[str]
    main_area_id: str
    supervisor_teacher_ids: frozenset[str]


@dataclass(frozen=True)
class PlannerTeacher:
    """Teacher snapshot used by the pure planner."""

    teacher_id: str
    full_time: bool
    area_ids: frozenset[str]
    degree_ids: frozenset[str]
    availability_factor: Decimal
    service_count: int
    capacity_units: Decimal
    last_served_at: datetime | None


@dataclass(frozen=True)
class CandidateTriple:
    president: PlannerTeacher
    first_vocal: PlannerTeacher
    second_vocal: PlannerTeacher

    @property
    def members(self) -> tuple[PlannerTeacher, PlannerTeacher, PlannerTeacher]:
        return (self.president, self.first_vocal, self.second_vocal)


@dataclass(frozen=True)
class CandidateSet:
    president: tuple[PlannerTeacher, ...]
    first_vocal: tuple[PlannerTeacher, ...]
    second_vocal: tuple[PlannerTeacher, ...]
    triples: tuple[CandidateTriple, ...]
    blocking_rules: tuple[str, ...]


@dataclass(frozen=True)
class PlannedMember:
    teacher_id: str
    role: CommitteeMemberRole
    full_time_snapshot: bool
    area_ids: tuple[str, ...]
    degree_ids: tuple[str, ...]
    service_count: int
    weighted_load: Decimal
    rule_trace: dict[str, Any]


@dataclass(frozen=True)
class PlannedCommittee:
    attempt_id: str
    thesis_id: str
    members: tuple[PlannedMember, ...]


@dataclass(frozen=True)
class CommitteePlanDiagnostic:
    code: str
    attempt_id: str | None
    thesis_id: str | None
    message: str
    blocking_rules: tuple[str, ...]


@dataclass(frozen=True)
class CommitteePlanResult:
    policy_version: str
    assignments: tuple[PlannedCommittee, ...]
    diagnostics: tuple[CommitteePlanDiagnostic, ...]


@dataclass(frozen=True)
class CommitteePlanRequest:
    policy_version: str
    targets: tuple[CommitteeTarget, ...]
    teachers: tuple[PlannerTeacher, ...]
    node_budget: int = _DEFAULT_NODE_BUDGET


class CommitteePlanner(Protocol):
    """Pure planning port used by the committee run service."""

    def plan(self, request: CommitteePlanRequest) -> CommitteePlanResult:
        """Return one assignment or one diagnostic per target."""


def _is_assignable(teacher: PlannerTeacher, target: CommitteeTarget) -> bool:
    return (
        teacher.full_time
        and teacher.teacher_id not in target.supervisor_teacher_ids
        and teacher.availability_factor > 0
        and teacher.capacity_units > 0
    )


def _degree_matches(teacher: PlannerTeacher, target: CommitteeTarget) -> bool:
    return bool(teacher.degree_ids & target.degree_ids)


def _area_matches(teacher: PlannerTeacher, target: CommitteeTarget) -> bool:
    return bool(teacher.area_ids & target.area_ids)


def _second_vocal_area_matches(teacher: PlannerTeacher, target: CommitteeTarget) -> bool:
    shared = _area_matches(teacher, target)
    if target.degree_level == DegreeLevel.MASTER.value:
        return shared
    return not shared


def generate_candidates(
    target: CommitteeTarget,
    teachers: tuple[PlannerTeacher, ...],
) -> CandidateSet:
    """Generate every hard-constraint-valid triple for one target."""

    assignable = tuple(
        sorted(
            (teacher for teacher in teachers if _is_assignable(teacher, target)),
            key=lambda teacher: teacher.teacher_id,
        )
    )
    president = tuple(
        teacher
        for teacher in assignable
        if _degree_matches(teacher, target) and _area_matches(teacher, target)
    )
    first_vocal = tuple(
        teacher
        for teacher in assignable
        if _degree_matches(teacher, target) and _area_matches(teacher, target)
    )
    second_vocal = tuple(
        teacher for teacher in assignable if _second_vocal_area_matches(teacher, target)
    )

    triples: list[CandidateTriple] = []
    for candidate_president, candidate_first, candidate_second in product(
        president,
        first_vocal,
        second_vocal,
    ):
        teacher_ids = {
            candidate_president.teacher_id,
            candidate_first.teacher_id,
            candidate_second.teacher_id,
        }
        if len(teacher_ids) != 3:
            continue
        if target.main_area_id not in (candidate_president.area_ids | candidate_first.area_ids):
            continue
        triples.append(
            CandidateTriple(
                president=candidate_president,
                first_vocal=candidate_first,
                second_vocal=candidate_second,
            )
        )
    triples.sort(key=lambda triple: tuple(member.teacher_id for member in triple.members))

    blocking: list[str] = []
    if not assignable:
        blocking.append("NO_ELIGIBLE_TEACHER")
    else:
        if not president:
            blocking.append("PRESIDENT_UNAVAILABLE")
        if not first_vocal:
            blocking.append("FIRST_VOCAL_UNAVAILABLE")
        if not second_vocal:
            blocking.append("SECOND_VOCAL_UNAVAILABLE")
        if not triples and president and first_vocal and second_vocal:
            if not any(
                target.main_area_id in (p.area_ids | v.area_ids)
                for p in president
                for v in first_vocal
            ):
                blocking.append("MAIN_AREA_COVERAGE")
            else:
                blocking.append("DISTINCT_MEMBERS")

    return CandidateSet(
        president=president,
        first_vocal=first_vocal,
        second_vocal=second_vocal,
        triples=tuple(triples),
        blocking_rules=tuple(blocking),
    )


def _weighted_load(teacher: PlannerTeacher, extra: int = 0) -> Decimal:
    return Decimal(teacher.service_count + extra) / teacher.capacity_units


def _rule_trace(
    target: CommitteeTarget,
    teacher: PlannerTeacher,
    role: CommitteeMemberRole,
) -> dict[str, Any]:
    return {
        "full_time": teacher.full_time,
        "supervisor": False,
        "degree": (
            _degree_matches(teacher, target)
            if role is not CommitteeMemberRole.SECOND_VOCAL
            else None
        ),
        "area_intersection": sorted(teacher.area_ids & target.area_ids),
        "main_area": target.main_area_id in teacher.area_ids,
        "second_vocal_area_rule": (
            "SHARED_AREA" if target.degree_level == DegreeLevel.MASTER.value else "NO_SHARED_AREA"
        ),
        "availability_factor": str(teacher.availability_factor),
        "service_count": teacher.service_count,
        "capacity_units": str(teacher.capacity_units),
        "weighted_load": str(_weighted_load(teacher)),
    }


def _planned_member(
    target: CommitteeTarget,
    teacher: PlannerTeacher,
    role: CommitteeMemberRole,
) -> PlannedMember:
    return PlannedMember(
        teacher_id=teacher.teacher_id,
        role=role,
        full_time_snapshot=teacher.full_time,
        area_ids=tuple(sorted(teacher.area_ids)),
        degree_ids=tuple(sorted(teacher.degree_ids)),
        service_count=teacher.service_count,
        weighted_load=_weighted_load(teacher),
        rule_trace=_rule_trace(target, teacher, role),
    )


def _loads(
    teachers: tuple[PlannerTeacher, ...],
) -> dict[str, Decimal]:
    return {
        teacher.teacher_id: _weighted_load(teacher)
        for teacher in teachers
        if teacher.capacity_units > 0
    }


def _objective_key(
    loads: dict[str, Decimal],
    triple: CandidateTriple,
) -> tuple[Any, ...]:
    values = tuple(loads.values()) or (Decimal("0"),)
    maximum = max(values)
    mean = sum(values, Decimal("0")) / Decimal(len(values))
    variance = sum((value - mean) ** 2 for value in values)
    recency = tuple(
        (
            member.last_served_at or _MIN_SERVICE_AT,
            member.teacher_id,
        )
        for member in triple.members
    )
    return (
        maximum,
        variance,
        recency,
        tuple(member.teacher_id for member in triple.members),
    )


def _plan_key(
    loads: dict[str, Decimal],
    chosen: list[tuple[CommitteeTarget, CandidateTriple]],
) -> tuple[Any, ...]:
    values = tuple(loads.values()) or (Decimal("0"),)
    maximum = max(values)
    mean = sum(values, Decimal("0")) / Decimal(len(values))
    variance = sum((value - mean) ** 2 for value in values)
    recency = tuple(
        (
            member.last_served_at or _MIN_SERVICE_AT,
            member.teacher_id,
        )
        for _target, triple in chosen
        for member in triple.members
    )
    teacher_ids = tuple(
        member.teacher_id for _target, triple in chosen for member in triple.members
    )
    return (maximum, variance, recency, teacher_ids)


def _candidate_key(
    loads: dict[str, Decimal],
    triple: CandidateTriple,
) -> tuple[Any, ...]:
    projected = dict(loads)
    for member in triple.members:
        projected[member.teacher_id] = projected[member.teacher_id] + Decimal("1")
    return _objective_key(projected, triple)


def _applied_loads(
    loads: dict[str, Decimal],
    triple: CandidateTriple,
) -> dict[str, Decimal]:
    projected = dict(loads)
    for member in triple.members:
        projected[member.teacher_id] = projected[member.teacher_id] + Decimal("1")
    return projected


def _assignment(target: CommitteeTarget, triple: CandidateTriple) -> PlannedCommittee:
    return PlannedCommittee(
        attempt_id=target.attempt_id,
        thesis_id=target.thesis_id,
        members=(
            _planned_member(target, triple.president, CommitteeMemberRole.PRESIDENT),
            _planned_member(
                target,
                triple.first_vocal,
                CommitteeMemberRole.FIRST_VOCAL,
            ),
            _planned_member(
                target,
                triple.second_vocal,
                CommitteeMemberRole.SECOND_VOCAL,
            ),
        ),
    )


class DeterministicBacktrackingPlanner:
    """Deterministic bounded backtracking with a greedy fallback."""

    def plan(self, request: CommitteePlanRequest) -> CommitteePlanResult:
        candidates = {
            target.attempt_id: generate_candidates(target, request.teachers)
            for target in request.targets
        }
        targets = tuple(
            target for target in request.targets if candidates[target.attempt_id].triples
        )
        targets = tuple(
            sorted(
                targets,
                key=lambda target: (
                    len(candidates[target.attempt_id].triples),
                    target.attempt_id,
                ),
            )
        )
        diagnostics = tuple(
            CommitteePlanDiagnostic(
                code="COMMITTEE_INFEASIBLE",
                attempt_id=target.attempt_id,
                thesis_id=target.thesis_id,
                message=("No committee triple satisfies the hard constraints for this attempt."),
                blocking_rules=candidates[target.attempt_id].blocking_rules,
            )
            for target in request.targets
            if not candidates[target.attempt_id].triples
        )
        if not targets:
            return CommitteePlanResult(
                policy_version=request.policy_version,
                assignments=(),
                diagnostics=diagnostics,
            )

        base_loads = _loads(request.teachers)
        best: tuple[tuple[Any, ...], tuple[tuple[CommitteeTarget, CandidateTriple], ...]] | None = (
            None
        )
        nodes = 0

        def search(
            index: int,
            loads: dict[str, Decimal],
            chosen: list[tuple[CommitteeTarget, CandidateTriple]],
        ) -> None:
            nonlocal best, nodes
            nodes += 1
            if nodes > request.node_budget:
                return
            if index == len(targets):
                key = _plan_key(loads, chosen)
                if best is None or key < best[0]:
                    best = (key, tuple(chosen))
                return
            target = targets[index]
            ordered = sorted(
                candidates[target.attempt_id].triples,
                key=lambda triple: _candidate_key(loads, triple),
            )
            for triple in ordered:
                chosen.append((target, triple))
                search(index + 1, _applied_loads(loads, triple), chosen)
                chosen.pop()
                if nodes > request.node_budget:
                    return

        search(0, base_loads, [])

        if best is None:
            chosen: list[tuple[CommitteeTarget, CandidateTriple]] = []
            loads = dict(base_loads)
            for target in targets:
                triple = min(
                    candidates[target.attempt_id].triples,
                    key=lambda candidate: _candidate_key(loads, candidate),
                )
                chosen.append((target, triple))
                loads = _applied_loads(loads, triple)
        else:
            chosen = list(best[1])

        order = {target.attempt_id: index for index, target in enumerate(request.targets)}
        chosen.sort(key=lambda item: order[item[0].attempt_id])
        return CommitteePlanResult(
            policy_version=request.policy_version,
            assignments=tuple(_assignment(target, triple) for target, triple in chosen),
            diagnostics=diagnostics,
        )
