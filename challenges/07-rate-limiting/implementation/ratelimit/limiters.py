"""Rate limiters. `cost` is 1 for request limits, or the number of tokens for token limits.

Every limiter takes the current time as an argument, so tests and benchmarks need no waiting.
"""

from __future__ import annotations

from collections import deque


class FixedWindow:
    """Count per clock window. Cheap, but two full windows can land back to back."""

    def __init__(self, limit: float, window: float) -> None:
        self.limit, self.window = limit, window
        self.current, self.used = -1, 0.0

    def allow(self, now: float, cost: float = 1) -> bool:
        n = int(now // self.window)
        if n != self.current:
            self.current, self.used = n, 0.0
        if self.used + cost > self.limit:
            return False
        self.used += cost
        return True


class SlidingLog:
    """Remember every accepted request. Exact, but memory grows with traffic."""

    def __init__(self, limit: float, window: float) -> None:
        self.limit, self.window = limit, window
        self.log: deque[tuple[float, float]] = deque()
        self.used = 0.0

    def allow(self, now: float, cost: float = 1) -> bool:
        while self.log and now - self.log[0][0] >= self.window:
            self.used -= self.log.popleft()[1]
        if self.used + cost > self.limit:
            return False
        self.log.append((now, cost))
        self.used += cost
        return True


class SlidingCounter:
    """Two counters. Assumes the previous window's traffic was spread evenly."""

    def __init__(self, limit: float, window: float) -> None:
        self.limit, self.window = limit, window
        self.current, self.used, self.previous = -1, 0.0, 0.0

    def allow(self, now: float, cost: float = 1) -> bool:
        n = int(now // self.window)
        if n != self.current:
            self.previous = self.used if n == self.current + 1 else 0.0
            self.current, self.used = n, 0.0
        overlap = 1 - (now % self.window) / self.window
        if self.previous * overlap + self.used + cost > self.limit:
            return False
        self.used += cost
        return True


class TokenBucket:
    """Refills at a steady rate. `burst` is how much can be spent at once."""

    def __init__(self, limit: float, window: float, burst: float | None = None) -> None:
        self.rate = limit / window
        self.burst = limit if burst is None else burst
        self.level, self.updated = self.burst, 0.0

    def _refill(self, now: float) -> None:
        self.level = min(self.burst, self.level + max(0.0, now - self.updated) * self.rate)
        self.updated = max(self.updated, now)

    def allow(self, now: float, cost: float = 1) -> bool:
        self._refill(now)
        if self.level + 1e-9 < cost:
            return False
        self.level -= cost
        return True

    def retry_after(self, now: float, cost: float = 1) -> float:
        """Seconds until `cost` fits, or infinity if it never will."""
        self._refill(now)
        return float("inf") if cost > self.burst else max(0.0, (cost - self.level) / self.rate)

    def settle(self, now: float, reserved: float, actual: float) -> None:
        """Correct a guess. LLM output length is unknown up front, so reserve first and settle after.

        The level can go below zero. Later requests then wait until the debt is repaid.
        """
        self._refill(now)
        self.level = min(self.burst, self.level + reserved - actual)
