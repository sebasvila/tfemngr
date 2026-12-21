"""Shared exceptional-approval eligibility rules for review and overview reads."""

from __future__ import annotations

from collections.abc import Iterable

from backend.modules.enrolment.models import ThesisAttempt
from backend.shared.domain import ThesisAttemptStatus
from backend.shared.time import as_utc

EXCEPTIONAL_APPROVAL_ATTEMPT_STATUSES = frozenset(
    {
        ThesisAttemptStatus.UNDER_REVIEW.value,
        ThesisAttemptStatus.EXPIRED.value,
    }
)


def exceptional_attempt_status_allowed(status: str) -> bool:
    """Whether an attempt status can be exceptionally approved."""

    return status in EXCEPTIONAL_APPROVAL_ATTEMPT_STATUSES


def later_attempt_exists(
    target: ThesisAttempt,
    attempts: Iterable[ThesisAttempt],
) -> bool:
    """Whether another attempt exists after the target in its thesis/term."""

    target_created = as_utc(target.created_at)
    for attempt in attempts:
        if attempt.id == target.id:
            continue
        if attempt.thesis_id != target.thesis_id or attempt.term_id != target.term_id:
            continue
        created = as_utc(attempt.created_at)
        if created > target_created or (created == target_created and attempt.id > target.id):
            return True
    return False


def exceptional_approval_candidate(
    target: ThesisAttempt,
    attempts: Iterable[ThesisAttempt],
) -> bool:
    """Whether the target attempt passes the state and later-attempt guards."""

    return exceptional_attempt_status_allowed(target.status) and not later_attempt_exists(
        target,
        attempts,
    )


__all__ = [
    "EXCEPTIONAL_APPROVAL_ATTEMPT_STATUSES",
    "exceptional_approval_candidate",
    "exceptional_attempt_status_allowed",
    "later_attempt_exists",
]
