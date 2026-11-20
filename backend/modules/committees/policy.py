"""Code-defined committee policy constants."""

from __future__ import annotations

from backend.shared.domain import CommitteeMemberRole

COMMITTEE_POLICY_VERSION = "committee-policy-v1"
COMMITTEE_FAIRNESS_WINDOW_YEARS = 2
COMMITTEE_ISSUE_CUTOFF_WEEKS_DEFAULT = 2
COMMITTEE_ISSUE_CUTOFF_WEEKS_MAX = 52
COMMITTEE_ROLES: tuple[CommitteeMemberRole, ...] = (
    CommitteeMemberRole.PRESIDENT,
    CommitteeMemberRole.FIRST_VOCAL,
    CommitteeMemberRole.SECOND_VOCAL,
)
