"""In-process sliding-window rate limiting for authentication attempts.

The Phase 0 deployment runs one API process and one worker. Durable account
lockout lives in the database; this limiter protects the password hashing path
against rapid attempts before an account lock is reached. A future multi-process
deployment will replace it with a shared limiter behind the same interface.
"""

from __future__ import annotations

import math
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable


class SlidingWindowRateLimiter:
    """Allow at most ``limit`` events per key in a moving time window."""

    def __init__(
        self,
        *,
        limit: int,
        window_seconds: int,
        clock: Callable[[], float] = time.monotonic,
        max_keys: int = 10_000,
    ) -> None:
        if limit < 1 or window_seconds < 1:
            raise ValueError("rate limit and window must be positive")
        if max_keys < 1:
            raise ValueError("max_keys must be positive")
        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = clock
        self._max_keys = max_keys
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, cutoff: float) -> None:
        stale = [key for key, events in self._events.items() if not events or events[-1] <= cutoff]
        for key in stale:
            self._events.pop(key, None)

    def consume(self, key: str) -> float | None:
        """Record an attempt and return a retry delay when it is over the limit."""

        now = self._clock()
        cutoff = now - self.window_seconds
        with self._lock:
            if key not in self._events and len(self._events) >= self._max_keys:
                self._prune(cutoff)
                while len(self._events) >= self._max_keys:
                    self._events.pop(next(iter(self._events)), None)
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= self.limit:
                retry_after = self.window_seconds - (now - events[0])
                return max(0.0, math.ceil(retry_after))
            events.append(now)
            return None

    def reset(self, key: str) -> None:
        """Clear the window for a key after a successful authentication."""

        with self._lock:
            self._events.pop(key, None)

    def clear(self) -> None:
        """Clear all windows. Used by tests and administrative reset paths."""

        with self._lock:
            self._events.clear()
