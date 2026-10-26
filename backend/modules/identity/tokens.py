"""Opaque token generation and digest helpers."""

from __future__ import annotations

import hashlib
import secrets


def new_token() -> str:
    """Return a URL-safe opaque token with 256 bits of entropy."""

    return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
    """Return the stable SHA-256 digest stored in the database."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def tokens_equal(left: str, right: str) -> bool:
    """Compare tokens without leaking a prefix through timing."""

    return secrets.compare_digest(left, right)
