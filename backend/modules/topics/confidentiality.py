"""Confidentiality windows and embargo calculations."""

from __future__ import annotations

from calendar import monthrange
from datetime import datetime

from backend.modules.topics.models import ConfidentialityRequest
from backend.shared.domain import ConfidentialityReason, ConfidentialityStatus
from backend.shared.time import as_utc

CONFIDENTIALITY_WINDOWS: dict[ConfidentialityReason, int] = {
    ConfidentialityReason.NON_ANONYMIZABLE_PERSONAL_DATA: 24,
    ConfidentialityReason.CONFIDENTIAL_INDUSTRY_CONTRACT: 24,
    ConfidentialityReason.INVENTION_OR_PATENT: 6,
}


def add_months(value: datetime, months: int) -> datetime:
    """Add calendar months, clamping the day to the target month length."""

    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def embargo_until(value: ConfidentialityRequest) -> datetime | None:
    """Return the embargo end for an approved request, if decided."""

    if value.status != ConfidentialityStatus.APPROVED.value or value.decided_at is None:
        return None
    return add_months(as_utc(value.decided_at), value.window_months)
