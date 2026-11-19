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
# A call run can hold a few hundred targets. Materialising and comparing every
# hard-constraint-valid triple for every target is cubic in the teacher pool, so
# the planner keeps a deterministic, fairness-ordered shortlist per target and a
# bounded branch width. The shortlist is exhaustive whenever a target has fewer
# valid triples than the limit, so feasibility is never lost.
_DEFAULT_TRIPLE_LIMIT = 24
_SEARCH_SCAN_WIDTH = 12
_SEARCH_BRANCH_WIDTH = 4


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
    nodes_visited: int = 0
    budget_exhausted: bool = False
    candidate_count: int = 0


@dataclass(frozen=True)
class CommitteePlanRequest:
    policy_version: str
    targets: tuple[CommitteeTarget, ...]
    teachers: tuple[PlannerTeacher, ...]
    node_budget: int = _DEFAULT_NODE_BUDGET
    triple_limit: int = _DEFAULT_TRIPLE_LIMIT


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


def member_rule_violations(
    target: CommitteeTarget,
    teacher: PlannerTeacher,
    role: CommitteeMemberRole,
) -> tuple[str, ...]:
    """Return the hard rules a role candidate violates.

    Used to revalidate an additional-call committee before reuse. The empty
    tuple means the member is still eligible for that role.
    """

    violations: list[str] = []
    if not teacher.full_time:
        violations.append("FULL_TIME")
    if teacher.teacher_id in target.supervisor_teacher_ids:
        violations.append("SUPERVISOR")
    if role is CommitteeMemberRole.SECOND_VOCAL:
        if not _second_vocal_area_matches(teacher, target):
            violations.append("SECOND_VOCAL_AREA")
    else:
        if not _degree_matches(teacher, target):
            violations.append("DEGREE")
        if not _area_matches(teacher, target):
            violations.append(f"{role.value}_AREA")
    if teacher.availability_factor <= 0:
        violations.append("AVAILABILITY")
    if teacher.capacity_units <= 0:
        violations.append("SERVICE_CAPACITY")
    return tuple(violations)


def _static_key(teacher: PlannerTeacher) -> tuple[Decimal, datetime, str]:
    return (
        _weighted_load(teacher),
        teacher.last_served_at or _MIN_SERVICE_AT,
        teacher.teacher_id,
    )


def generate_candidates(
    target: CommitteeTarget,
    teachers: tuple[PlannerTeacher, ...],
    *,
    limit: int | None = None,
) -> CandidateSet:
    """Generate hard-constraint-valid triples for one target.

    Without ``limit`` every valid triple is returned. With a limit, pools are
    walked from the lowest current weighted load, oldest service, and stable
    teacher ID, and generation stops once the limit is reached. When a target
    has fewer valid triples than the limit the result is exhaustive.
    """

    assignable = tuple(
        sorted(
            (teacher for teacher in teachers if _is_assignable(teacher, target)),
            key=_static_key,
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
    complete = True
    for candidate_president, candidate_first, candidate_second in product(
        president,
        first_vocal,
        second_vocal,
    ):
        if limit is not None and len(triples) >= limit:
            complete = False
            break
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
        if not triples and complete and president and first_vocal and second_vocal:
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


def plan_member(
    target: CommitteeTarget,
    teacher: PlannerTeacher,
    role: CommitteeMemberRole,
) -> PlannedMember:
    """Build one member snapshot for a target, used by committee reuse."""

    return _planned_member(target, teacher, role)


class _LoadState:
    """Incremental weighted-load state with O(1) apply and undo.

    The planning objective needs, after each candidate triple, the maximum
    weighted load and the variance across assignable teachers. Both are kept
    exactly with ``Decimal`` values so plan comparisons never depend on binary
    floating-point rounding.
    """

    __slots__ = (
        "values",
        "total",
        "squares",
        "maximum",
        "count",
        "_float_values",
        "_float_total",
        "_float_squares",
        "_float_maximum",
    )

    def __init__(self, values: dict[str, Decimal]) -> None:
        self.values = values
        self.count = len(values)
        self.total = sum(values.values(), Decimal("0"))
        self.squares = sum((value * value for value in values.values()), Decimal("0"))
        self.maximum = max(values.values()) if values else Decimal("0")
        self._float_values = {teacher_id: float(value) for teacher_id, value in values.items()}
        self._float_total = sum(self._float_values.values())
        self._float_squares = sum(value * value for value in self._float_values.values())
        self._float_maximum = max(self._float_values.values(), default=0.0)

    def projected(self, triple: CandidateTriple, increments: dict[str, Decimal]) -> tuple[Any, ...]:
        """Return the branch-ordering key after applying ``triple``.

        Ordering only decides which branches a bounded search explores first, so
        it uses floating point for speed. The plan comparison at every leaf and
        the returned plan use exact ``Decimal`` arithmetic instead.
        """

        total = self._float_total
        squares = self._float_squares
        maximum = self._float_maximum
        for member in triple.members:
            delta = float(increments[member.teacher_id])
            current = self._float_values[member.teacher_id]
            raised = current + delta
            total += delta
            squares += (raised * raised) - (current * current)
            if raised > maximum:
                maximum = raised
        spread = (self.count * squares) - (total * total)
        return (maximum, spread, self._recency(triple))

    def apply(
        self,
        triple: CandidateTriple,
        increments: dict[str, Decimal],
    ) -> tuple[
        list[tuple[str, Decimal]],
        Decimal,
        Decimal,
        Decimal,
        list[tuple[str, float]],
        float,
        float,
        float,
    ]:
        previous_values: list[tuple[str, Decimal]] = []
        previous_float_values: list[tuple[str, float]] = []
        previous_total = self.total
        previous_squares = self.squares
        previous_maximum = self.maximum
        previous_float_total = self._float_total
        previous_float_squares = self._float_squares
        previous_float_maximum = self._float_maximum
        for member in triple.members:
            delta = increments[member.teacher_id]
            current = self.values[member.teacher_id]
            previous_values.append((member.teacher_id, current))
            raised = current + delta
            self.values[member.teacher_id] = raised
            self.squares += (raised * raised) - (current * current)
            if raised > self.maximum:
                self.maximum = raised

            float_delta = float(delta)
            float_current = self._float_values[member.teacher_id]
            previous_float_values.append((member.teacher_id, float_current))
            float_raised = float_current + float_delta
            self._float_values[member.teacher_id] = float_raised
            self._float_squares += (float_raised * float_raised) - (float_current * float_current)
            if float_raised > self._float_maximum:
                self._float_maximum = float_raised
        self.total = previous_total + sum(
            (increments[member.teacher_id] for member in triple.members),
            Decimal("0"),
        )
        self._float_total = previous_float_total + sum(
            (float(increments[member.teacher_id]) for member in triple.members),
            0.0,
        )
        return (
            previous_values,
            previous_total,
            previous_squares,
            previous_maximum,
            previous_float_values,
            previous_float_total,
            previous_float_squares,
            previous_float_maximum,
        )

    def undo(
        self,
        snapshot: tuple[
            list[tuple[str, Decimal]],
            Decimal,
            Decimal,
            Decimal,
            list[tuple[str, float]],
            float,
            float,
            float,
        ],
    ) -> None:
        (
            previous_values,
            total,
            squares,
            maximum,
            previous_float_values,
            float_total,
            float_squares,
            float_maximum,
        ) = snapshot
        for teacher_id, value in previous_values:
            self.values[teacher_id] = value
        for teacher_id, float_value in previous_float_values:
            self._float_values[teacher_id] = float_value
        self.total = total
        self.squares = squares
        self.maximum = maximum
        self._float_total = float_total
        self._float_squares = float_squares
        self._float_maximum = float_maximum

    def plan_key(self, chosen: list[tuple[CommitteeTarget, CandidateTriple]]) -> tuple[Any, ...]:
        """Return the exact lexicographic objective key of a complete plan.

        Kept as the reference definition of the objective for tests and
        diagnostics; the search compares the cheap leading pair first and uses
        per-target recency ranks only when that pair ties.
        """

        spread = (self.count * self.squares) - (self.total * self.total)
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
        return (self.maximum, spread, recency, teacher_ids)

    @property
    def head_key(self) -> tuple[Decimal, Decimal]:
        """Return the cheap leading part of the plan objective."""

        return (
            self.maximum,
            (self.count * self.squares) - (self.total * self.total),
        )

    @staticmethod
    def _recency(triple: CandidateTriple) -> tuple[tuple[datetime, str], ...]:
        return tuple(
            (member.last_served_at or _MIN_SERVICE_AT, member.teacher_id)
            for member in triple.members
        )


def _load_state(teachers: tuple[PlannerTeacher, ...]) -> _LoadState:
    return _LoadState(
        {
            teacher.teacher_id: _weighted_load(teacher)
            for teacher in teachers
            if teacher.capacity_units > 0
        }
    )


def _increments(teachers: tuple[PlannerTeacher, ...]) -> dict[str, Decimal]:
    return {
        teacher.teacher_id: Decimal("1") / teacher.capacity_units
        for teacher in teachers
        if teacher.capacity_units > 0
    }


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
            target.attempt_id: generate_candidates(
                target,
                request.teachers,
                limit=request.triple_limit,
            )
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
        candidate_count = sum(
            len(candidates[target.attempt_id].triples) for target in request.targets
        )
        if not targets:
            return CommitteePlanResult(
                policy_version=request.policy_version,
                assignments=(),
                diagnostics=diagnostics,
                candidate_count=candidate_count,
            )

        state = _load_state(request.teachers)
        increments = _increments(request.teachers)
        ranks = {
            target.attempt_id: {
                triple: rank
                for rank, triple in enumerate(
                    sorted(
                        candidates[target.attempt_id].triples,
                        key=lambda triple: (
                            _LoadState._recency(triple),
                            tuple(member.teacher_id for member in triple.members),
                        ),
                    )
                )
            }
            for target in targets
        }
        best: (
            tuple[
                tuple[Decimal, Decimal, int],
                tuple[tuple[CommitteeTarget, CandidateTriple], ...],
            ]
            | None
        ) = None
        rank_base = request.triple_limit + 1
        nodes = 0
        budget_exhausted = False

        def search(
            index: int,
            chosen: list[tuple[CommitteeTarget, CandidateTriple]],
            sequence: int,
        ) -> None:
            nonlocal best, nodes, budget_exhausted
            nodes += 1
            if nodes > request.node_budget:
                budget_exhausted = True
                return
            if index == len(targets):
                head = state.head_key
                key = (head[0], head[1], sequence)
                if best is None or key < best[0]:
                    best = (key, tuple(chosen))
                return
            target = targets[index]
            shortlist = candidates[target.attempt_id].triples
            scored = [
                (state.projected(triple, increments), triple)
                for triple in shortlist[:_SEARCH_SCAN_WIDTH]
            ]
            scored.sort(key=lambda item: item[0])
            for _key, triple in scored[:_SEARCH_BRANCH_WIDTH]:
                snapshot = state.apply(triple, increments)
                chosen.append((target, triple))
                search(
                    index + 1,
                    chosen,
                    (sequence * rank_base) + ranks[target.attempt_id][triple],
                )
                chosen.pop()
                state.undo(snapshot)
                if budget_exhausted:
                    return

        search(0, [], 0)

        if best is None:
            chosen: list[tuple[CommitteeTarget, CandidateTriple]] = []
            for target in targets:
                triple = min(
                    candidates[target.attempt_id].triples,
                    key=lambda candidate: state.projected(candidate, increments),
                )
                chosen.append((target, triple))
                state.apply(triple, increments)
        else:
            chosen = list(best[1])

        order = {target.attempt_id: index for index, target in enumerate(request.targets)}
        chosen.sort(key=lambda item: order[item[0].attempt_id])
        return CommitteePlanResult(
            policy_version=request.policy_version,
            assignments=tuple(_assignment(target, triple) for target, triple in chosen),
            diagnostics=diagnostics,
            nodes_visited=nodes,
            budget_exhausted=budget_exhausted,
            candidate_count=candidate_count,
        )
