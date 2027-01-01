import asyncio
import random

import pytest

from llm_lab.virtual_time import run_virtual
from resilience.breaker import CircuitBreaker
from resilience.client import Policy, ResilientClient
from resilience.errors import AllFailed, BadRequest, CircuitOpen, RateLimited, Unavailable


class Script:
    """Plays back a list of results: an exception is raised, a number is slept, text is returned."""

    def __init__(self, *steps):
        self.steps, self.calls = list(steps), 0

    async def __call__(self, prompt):
        self.calls += 1
        step = self.steps.pop(0) if len(self.steps) > 1 else self.steps[0]
        if isinstance(step, Exception):
            raise step
        if isinstance(step, (int, float)):
            await asyncio.sleep(step)
            return "late"
        return step


def call(policy, n=1, **providers):
    """Make n calls one after another. Returns results, elapsed simulated time and the client."""

    async def main():
        loop = asyncio.get_running_loop()
        client = ResilientClient(providers, policy, loop.time, random.Random(0))
        out = []
        for _ in range(n):
            try:
                out.append(await client.complete("q"))
            except AllFailed as e:
                out.append(e)
        return out, loop.time(), client

    return run_virtual(main())


def test_retry_recovers_from_a_temporary_error():
    a = Script(Unavailable(), Unavailable(), "ok")
    assert call(Policy(attempts=3), a=a)[0] == [("ok", "a")] and a.calls == 3


def test_bad_request_is_not_retried_or_sent_to_the_backup():
    a, b = Script(BadRequest()), Script("ok")
    (result,), _, _ = call(Policy(attempts=3, fallback=True), a=a, b=b)
    assert isinstance(result.causes["a"], BadRequest) and (a.calls, b.calls) == (1, 0)


def test_timeout_limits_each_attempt():
    (result,), elapsed, _ = call(Policy(timeout_s=2, attempts=2), a=Script(100))
    assert isinstance(result, AllFailed) and elapsed == pytest.approx(4)


def test_retry_after_is_respected():
    _, elapsed, _ = call(Policy(attempts=2, backoff_s=0.1), a=Script(RateLimited(retry_after=7), "ok"))
    assert elapsed >= 7


def test_clients_told_the_same_wait_do_not_return_together():
    client = ResilientClient({"a": Script("ok")}, Policy(attempts=2, backoff_s=1), lambda: 0.0, random.Random(0))
    waits = {client._wait_before(1, RateLimited(retry_after=5)) for _ in range(20)}
    assert len(waits) == 20 and min(waits) >= 5


def test_backoff_is_capped():
    _, elapsed, _ = call(Policy(attempts=10, backoff_s=1, max_backoff_s=2), a=Script(Unavailable()))
    assert elapsed <= 9 * 2


def test_fallback_says_who_answered():
    assert call(Policy(fallback=True), a=Script(Unavailable()), b=Script("ok"))[0] == [("ok", "b")]


def test_open_breaker_fails_fast_without_calling():
    a = Script(Unavailable())
    results, _, _ = call(Policy(breaker=True), n=8, a=a)
    assert a.calls == 5 and isinstance(results[-1].causes["a"], CircuitOpen)


def test_breaker_lets_one_probe_through_then_closes_or_reopens():
    now = [0.0]
    b = CircuitBreaker(lambda: now[0], failures=2, cooldown_s=10)
    b.failure()
    b.failure()
    assert b.state == "open" and not b.allow()
    now[0] = 10
    assert b.allow() and not b.allow()
    b.failure()
    assert b.state == "open"
    now[0] = 20
    assert b.allow()
    b.success()
    assert b.state == "closed" and b.allow()


def test_late_results_do_not_move_an_open_breaker():
    now = [0.0]
    b = CircuitBreaker(lambda: now[0], failures=1, cooldown_s=10)
    b.failure()
    now[0] = 9
    b.failure()
    b.success()
    assert b.state == "open"
    now[0] = 10
    assert b.state == "half_open"


def test_cancelled_probe_does_not_lock_the_breaker():
    async def main():
        loop = asyncio.get_running_loop()
        client = ResilientClient({"a": Script(100)}, Policy(breaker=True), loop.time)
        breaker = client.breakers["a"]
        for _ in range(5):
            breaker.failure()
        await asyncio.sleep(20)
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(client.complete("q"), 1)
        return breaker.allow()

    assert run_virtual(main())


def test_needs_a_provider():
    with pytest.raises(ValueError):
        ResilientClient({}, Policy(), lambda: 0.0)
