"""Send 600 requests through five kinds of trouble, on a simulated clock: python run_benchmark.py"""

from __future__ import annotations

import asyncio
import random
from collections.abc import Callable

from llm_lab import bench
from llm_lab.virtual_time import run_virtual
from resilience.client import POLICIES, ResilientClient
from resilience.errors import AllFailed, BadRequest, RateLimited, Unavailable

REQUESTS, GAP_S = 600, 0.2  # 5 requests a second for 2 minutes
USER_LIMIT_S = 30  # an answer after this is an answer nobody reads
OUTAGE = (30, 90)


class FakeProvider:
    def __init__(self, scenario: str, clock: Callable[[], float], seed: int) -> None:
        self.scenario, self.clock, self.rng = scenario, clock, random.Random(seed)
        self.calls = 0
        self.recent: list[float] = []

    async def __call__(self, prompt: str) -> str:
        self.calls += 1
        now, s = self.clock(), self.scenario
        in_outage = OUTAGE[0] <= now < OUTAGE[1]
        if s == "random_errors" and self.rng.random() < 0.2:
            await asyncio.sleep(0.2)
            raise Unavailable("503")
        if s == "outage" and in_outage:
            await asyncio.sleep(0.2)
            raise Unavailable("503")
        if s == "hanging" and in_outage:
            await asyncio.sleep(600)
        if s == "rate_limited":
            self.recent = [t for t in self.recent if now - t < 10]
            if len(self.recent) >= 40:  # 4 a second allowed, 5 a second arrive
                raise RateLimited("429", retry_after=10 - (now - self.recent[0]))
            self.recent.append(now)
        if s == "bad_requests" and prompt.endswith("7"):
            raise BadRequest("400")
        await asyncio.sleep(self.rng.uniform(0.5, 1.5))
        return f"answer to {prompt}"


SCENARIOS = {
    "random_errors": "1 call in 5 fails",
    "outage": "Every call fails from second 30 to second 90",
    "hanging": "Calls started from second 30 to second 90 never answer",
    "rate_limited": "The provider accepts 40 calls per 10 s and 50 arrive",
    "bad_requests": "1 request in 10 is invalid and can never succeed",
}


async def simulate(scenario: str, policy: str) -> dict:
    clock = asyncio.get_running_loop().time
    main, backup = FakeProvider(scenario, clock, 1), FakeProvider("bad_requests" if scenario == "bad_requests" else "healthy", clock, 2)
    client = ResilientClient({"main": main, "backup": backup}, POLICIES[policy], clock, random.Random(3))

    arrivals = random.Random(4)
    starts = [(i + arrivals.random()) * GAP_S for i in range(REQUESTS)]  # uneven, like real traffic

    async def user(i: int) -> tuple[bool, float]:
        await asyncio.sleep(starts[i])
        start = clock()
        try:
            await asyncio.wait_for(client.complete(f"q{i}"), USER_LIMIT_S)
            return True, clock() - start
        except (AllFailed, asyncio.TimeoutError):
            return False, clock() - start

    results = await asyncio.gather(*(user(i) for i in range(REQUESTS)))
    waits = sorted(t for _, t in results)
    return {"ok": sum(ok for ok, _ in results), "p95": waits[int(0.95 * len(waits))], "main": main.calls, "backup": backup.calls}


def run(a) -> list[dict]:
    rows = []
    for scenario in SCENARIOS:
        for policy in POLICIES:
            r = run_virtual(simulate(scenario, policy))
            rows.append({"Trouble": scenario, "Policy": policy, "Answered": f"{bench.pct(r['ok'], REQUESTS)}%",
                         "95% of users waited under": f"{r['p95']:.1f} s", "Calls to main": r["main"], "Calls to backup": r["backup"]})
    return rows


if __name__ == "__main__":
    bench.main(__file__, "Challenge 11", "Providers are scripted, seeds are fixed and time is simulated. The backup provider is always healthy "
               "here, which real ones are not.", run, legend=SCENARIOS)
