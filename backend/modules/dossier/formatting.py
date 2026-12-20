"""School-timezone formatting helpers for P3.4 notification variables."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from backend.shared.time import as_utc


def format_school_datetime(value: datetime, timezone: str = "Europe/Andorra") -> str:
    """Format an instant in the configured school timezone."""

    return as_utc(value).astimezone(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M")
