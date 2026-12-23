"""Shared character limits for P3.3 review text fields."""

from __future__ import annotations

from backend.shared.text_limits import PAGE_MAX_CHARS, PARAGRAPH_MAX_CHARS

CHECK_NOTES_MAX_CHARS = PARAGRAPH_MAX_CHARS
EXCEPTIONAL_REASON_MAX_CHARS = PARAGRAPH_MAX_CHARS
PRIVATE_NOTICE_MAX_CHARS = PAGE_MAX_CHARS

__all__ = [
    "CHECK_NOTES_MAX_CHARS",
    "EXCEPTIONAL_REASON_MAX_CHARS",
    "PRIVATE_NOTICE_MAX_CHARS",
]
