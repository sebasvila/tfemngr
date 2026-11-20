"""Code-defined scheduling policy and worker limits."""

from __future__ import annotations

from backend.modules.enrolment.models import ACTIVE_ATTEMPT_STATUSES
from backend.shared.domain import ThesisAttemptStatus

SCHEDULING_POLICY_VERSION = "scheduling-policy-v1"
DEFAULT_CONSECUTIVE_SERVICE_LIMIT = 3
DEFAULT_SOLVER_TIME_LIMIT_SECONDS = 300
SCHEDULING_SOLVER_SEED = 20261116
SCHEDULING_SOLVER_WORKERS = 1
SCHEDULING_RELATIVE_GAP_LIMIT = 0.01
SCHEDULING_MAX_ATTEMPTS = 3
SCHEDULING_LEASE_GRACE_SECONDS = 120

SCHEDULING_OBJECTIVE_STAGES: tuple[str, ...] = (
    "CHANGED_APPOINTMENTS",
    "DISTINCT_ROOMS",
    "GAPS",
    "EARLIER_SLOTS",
    "STABLE_TIE_BREAK",
)

# Scheduling stops before a defence act is recorded, so DEFENDED attempts are
# not schedulable even though the attempt itself remains active for other
# Phase 2 reads.
SCHEDULABLE_ATTEMPT_STATUSES: tuple[str, ...] = tuple(
    status.value
    for status in (
        ThesisAttemptStatus.ENROLLED,
        ThesisAttemptStatus.UNDER_REVIEW,
        ThesisAttemptStatus.APPROVED_FOR_DEFENCE,
    )
    if status.value in ACTIVE_ATTEMPT_STATUSES
)


def effective_consecutive_service_limit(value: int | None) -> int:
    return value if value is not None else DEFAULT_CONSECUTIVE_SERVICE_LIMIT


def effective_solver_time_limit(value: int | None) -> int:
    return value if value is not None else DEFAULT_SOLVER_TIME_LIMIT_SECONDS
