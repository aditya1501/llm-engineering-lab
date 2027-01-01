"""Circuit breaker: after repeated failures, stop calling for a while, then test with one request."""

from __future__ import annotations

from collections.abc import Callable


class CircuitBreaker:
    def __init__(self, clock: Callable[[], float], failures: int = 5, cooldown_s: float = 20) -> None:
        self.clock, self.limit, self.cooldown_s = clock, failures, cooldown_s
        self.failures = 0
        self.opened_at: float | None = None
        self.probing = False

    @property
    def state(self) -> str:
        if self.opened_at is None:
            return "closed"
        return "half_open" if self.clock() - self.opened_at >= self.cooldown_s else "open"

    def allow(self) -> bool:
        if self.state == "closed":
            return True
        if self.state == "open" or self.probing:
            return False
        self.probing = True  # exactly one request tests the water
        return True

    def _is_late(self) -> bool:
        """A call that started before the breaker opened must not close it or extend the cooldown."""
        return self.opened_at is not None and not self.probing

    def success(self) -> None:
        if self._is_late():
            return
        self.failures, self.opened_at, self.probing = 0, None, False

    def failure(self) -> None:
        if self._is_late():
            return
        self.failures += 1
        if self.probing or self.failures >= self.limit:
            self.opened_at, self.probing = self.clock(), False

    def release(self) -> None:
        """The request ended without telling us anything about the provider, for example it was cancelled."""
        self.probing = False
