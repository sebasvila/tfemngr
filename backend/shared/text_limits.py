"""Shared character-length categories for user-visible text fields.

These six categories are the application-wide text-length policy. Keep the
frontend mirror in ``frontend/src/forms/textLimits.ts`` aligned through the
contract tests.
"""

from __future__ import annotations

CODE_MAX_CHARS = 32
REFERENCE_MAX_CHARS = 80
LINE_MAX_CHARS = 140
PARAGRAPH_MAX_CHARS = 320
PAGE_MAX_CHARS = 2500
FILE_MAX_CHARS = 255

EMAIL_MAX_CHARS = PARAGRAPH_MAX_CHARS
DEFAULT_MIN_CHARS = 1
ACCESS_REASON_MIN_CHARS = 3
CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS = 10

TEXT_LIMITS = {
    "code": CODE_MAX_CHARS,
    "reference": REFERENCE_MAX_CHARS,
    "line": LINE_MAX_CHARS,
    "paragraph": PARAGRAPH_MAX_CHARS,
    "page": PAGE_MAX_CHARS,
    "file": FILE_MAX_CHARS,
}

__all__ = [
    "ACCESS_REASON_MIN_CHARS",
    "CODE_MAX_CHARS",
    "CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS",
    "DEFAULT_MIN_CHARS",
    "EMAIL_MAX_CHARS",
    "FILE_MAX_CHARS",
    "LINE_MAX_CHARS",
    "PAGE_MAX_CHARS",
    "PARAGRAPH_MAX_CHARS",
    "REFERENCE_MAX_CHARS",
    "TEXT_LIMITS",
]
