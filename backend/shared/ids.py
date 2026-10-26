"""Application-generated UUIDv7 identifiers.

RFC 9562 UUIDv7 embeds a Unix millisecond timestamp so records sort by creation
time without giving up the opacity of random identifiers. The generator keeps a
small in-process counter for identifiers created within the same millisecond,
which preserves ordering on the single API process used by the SQLite baseline.
"""

from __future__ import annotations

import secrets
import threading
import time
from uuid import UUID

_RANDOM_BITS = 62
_RAND_A_BITS = 12
_MAX_RAND_A = (1 << _RAND_A_BITS) - 1
_lock = threading.Lock()
_last_timestamp_ms = -1
_last_rand_a = 0


def new_uuid7() -> UUID:
    """Return a time-ordered UUIDv7 value."""

    global _last_rand_a, _last_timestamp_ms

    timestamp_ms = time.time_ns() // 1_000_000
    with _lock:
        if timestamp_ms > _last_timestamp_ms:
            _last_timestamp_ms = timestamp_ms
            _last_rand_a = secrets.randbits(_RAND_A_BITS)
        else:
            # Clock rollback or more than 4096 IDs in one millisecond: advance
            # the logical timestamp rather than emitting a duplicate or an
            # identifier that sorts before an earlier one.
            if _last_rand_a >= _MAX_RAND_A:
                _last_timestamp_ms += 1
                _last_rand_a = 0
            else:
                _last_rand_a += 1
            timestamp_ms = _last_timestamp_ms

        rand_a = _last_rand_a
        rand_b = secrets.randbits(_RANDOM_BITS)

    value = (timestamp_ms << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return UUID(int=value)


def new_uuid7_str() -> str:
    """Return a UUIDv7 as the canonical text representation stored in SQLite."""

    return str(new_uuid7())
