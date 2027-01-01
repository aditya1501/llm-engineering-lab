"""Alerts that compare recent requests with a healthy baseline."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Record:
    """What one finished request tells us. `grounded` is None when its answer was not checked."""

    error: bool
    latency_ms: float
    tokens: int
    grounded: bool | None = None


@dataclass(frozen=True)
class Baseline:
    error_rate: float
    latency_ms: float
    tokens: float
    grounded_rate: float

    @classmethod
    def learn(cls, records: list[Record]) -> Baseline:
        checked = [r.grounded for r in records if r.grounded is not None]
        if not records or not checked:
            raise ValueError("a baseline needs requests, and some of them must have checked answers")
        return cls(sum(r.error for r in records) / len(records), sum(r.latency_ms for r in records) / len(records),
                   sum(r.tokens for r in records) / len(records), sum(checked) / len(checked))


def rate_is_unusual(bad: int, n: int, expected: float, z: float = 4.0) -> bool:
    """True when `bad` out of `n` is more than z standard deviations above the expected rate."""
    expected = min(max(expected, 0.005), 0.995)  # a spotless baseline must not make one error an alarm
    return n > 0 and bad - n * expected > z * math.sqrt(n * expected * (1 - expected))


class Monitor:
    """signals: any of "errors", "latency", "tokens", "quality"."""

    def __init__(self, baseline: Baseline, signals: set[str], window: int = 100, quality_window: int = 40, growth: float = 1.3) -> None:
        self.baseline, self.signals, self.growth = baseline, signals, growth
        self.recent: deque[Record] = deque(maxlen=window)
        self.checked: deque[bool] = deque(maxlen=quality_window)

    def observe(self, r: Record) -> list[str]:
        """Add one request and return the signals that are alarming now."""
        self.recent.append(r)
        if r.grounded is not None:
            self.checked.append(r.grounded)
        alarms = []
        n = len(self.recent)
        if n == self.recent.maxlen:
            if rate_is_unusual(sum(x.error for x in self.recent), n, self.baseline.error_rate):
                alarms.append("errors")
            if sum(x.latency_ms for x in self.recent) / n > self.growth * self.baseline.latency_ms:
                alarms.append("latency")
            if sum(x.tokens for x in self.recent) / n > self.growth * self.baseline.tokens:
                alarms.append("tokens")
        if len(self.checked) == self.checked.maxlen:
            if rate_is_unusual(len(self.checked) - sum(self.checked), len(self.checked), 1 - self.baseline.grounded_rate):
                alarms.append("quality")
        return [a for a in alarms if a in self.signals]
