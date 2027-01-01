"""One client, with protections that can be added one at a time."""

from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from resilience.breaker import CircuitBreaker
from resilience.errors import AllFailed, CircuitOpen, ProviderError, Unavailable

Call = Callable[[str], Awaitable[str]]


@dataclass(frozen=True)
class Policy:
    timeout_s: float | None = None  # per attempt
    attempts: int = 1
    backoff_s: float = 0.0  # first wait; doubles each time, with random jitter
    max_backoff_s: float = 8.0
    breaker: bool = False
    fallback: bool = False  # try the next provider when this one fails


POLICIES = {
    "no_protection": Policy(),
    "timeout": Policy(timeout_s=5),
    "instant_retries": Policy(timeout_s=5, attempts=4),
    "backoff": Policy(timeout_s=5, attempts=4, backoff_s=0.5),
    "backoff_breaker": Policy(timeout_s=5, attempts=4, backoff_s=0.5, breaker=True),
    "all_with_fallback": Policy(timeout_s=5, attempts=2, backoff_s=0.5, breaker=True, fallback=True),
}


class ResilientClient:
    def __init__(self, providers: dict[str, Call], policy: Policy, clock: Callable[[], float], rng: random.Random | None = None) -> None:
        if not providers:
            raise ValueError("at least one provider is needed")
        self.providers = providers if policy.fallback else dict(list(providers.items())[:1])
        self.policy, self.rng = policy, rng or random.Random()
        self.breakers = {n: CircuitBreaker(clock) for n in self.providers} if policy.breaker else {}

    async def _attempt(self, name: str, prompt: str) -> str:
        breaker = self.breakers.get(name)
        if breaker and not breaker.allow():
            raise CircuitOpen(name)
        try:
            text = await asyncio.wait_for(self.providers[name](prompt), self.policy.timeout_s)
        except asyncio.TimeoutError as e:
            if breaker:
                breaker.failure()
            raise Unavailable("timed out") from e
        except ProviderError as e:
            if breaker:
                # a bad request proves the provider is up
                breaker.failure() if e.retryable else breaker.success()
            raise
        except BaseException:
            if breaker:
                breaker.release()
            raise
        if breaker:
            breaker.success()
        return text

    def _wait_before(self, retry: int, error: ProviderError) -> float:
        ceiling = min(self.policy.max_backoff_s, self.policy.backoff_s * 2 ** (retry - 1))
        # Random waits stop all clients from coming back at the same moment. That also matters after a 429,
        # where everyone is told the same time, so the random part is added on top.
        told_to_wait = (error.retry_after or 0) if self.policy.backoff_s else 0
        return told_to_wait + self.rng.uniform(0, ceiling)

    async def _call_provider(self, name: str, prompt: str) -> str:
        for attempt in range(1, self.policy.attempts + 1):
            try:
                return await self._attempt(name, prompt)
            except CircuitOpen:
                raise  # waiting here would only hold the user up
            except ProviderError as e:
                if not e.retryable or attempt == self.policy.attempts:
                    raise
                await asyncio.sleep(self._wait_before(attempt, e))
        raise AssertionError("unreachable: attempts is at least 1")

    async def complete(self, prompt: str) -> tuple[str, str]:
        """(answer, name of the provider that gave it)"""
        causes: dict[str, BaseException] = {}
        for name in self.providers:
            try:
                return await self._call_provider(name, prompt), name
            except ProviderError as e:
                causes[name] = e
                if not e.retryable:
                    break  # the request itself is wrong, so another provider will not help
        raise AllFailed(causes)
