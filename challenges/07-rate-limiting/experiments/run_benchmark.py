"""Simulated traffic against each limiter. No waiting and no network: python run_benchmark.py"""

from __future__ import annotations

import random

from llm_lab import bench
from ratelimit.limiters import FixedWindow, SlidingCounter, SlidingLog, TokenBucket

WINDOW = 60
REQUESTS = 60  # per window
TOKENS = 60_000  # per window
MAX_OUTPUT = 1_000


def busiest_window(accepted: list[tuple[float, float]]) -> float:
    """Largest total cost inside any 60-second span."""
    worst = total = 0.0
    start = 0
    for i, (t, cost) in enumerate(accepted):
        total += cost
        while t - accepted[start][0] >= WINDOW:
            total -= accepted[start][1]
            start += 1
        worst = max(worst, total)
        assert i >= start
    return worst


def traffic() -> dict[str, list[float]]:
    rng = random.Random(7)
    return {
        # one request every 1.25 s, which is below the limit
        "steady": [i * 1.25 for i in range(240)],
        # 60 requests just before a minute ends and 60 more just after
        "edge_burst": [55 + i * 0.05 for i in range(60)] + [60 + i * 0.05 for i in range(60)],
        # three times the limit at random moments
        "overload": sorted(rng.uniform(0, 300) for _ in range(900)),
    }


def request_rows() -> list[dict]:
    limiters = {
        "fixed_window": lambda: FixedWindow(REQUESTS, WINDOW), "sliding_log": lambda: SlidingLog(REQUESTS, WINDOW),
        "sliding_counter": lambda: SlidingCounter(REQUESTS, WINDOW), "token_bucket": lambda: TokenBucket(REQUESTS, WINDOW),
        "token_bucket_burst_10": lambda: TokenBucket(REQUESTS, WINDOW, burst=10),
    }
    rows = []
    for scenario, times in traffic().items():
        for name, make in limiters.items():
            limiter = make()
            accepted = [(t, 1.0) for t in times if limiter.allow(t)]
            worst = busiest_window(accepted)
            rows.append({"Limit": "60 requests/min", "Traffic": scenario, "Limiter": name, "Accepted": f"{len(accepted)}/{len(times)}",
                         "Busiest 60 s": int(worst), "Over the limit by": f"{max(0, round(100 * (worst / REQUESTS - 1)))}%"})
    return rows


def token_rows() -> list[dict]:
    """The same users send short and long prompts. What matters to the provider is tokens, not requests."""
    rng = random.Random(11)
    jobs = [(i * 1.5, rng.choice([300, 300, 300, 6_000]), rng.randint(50, MAX_OUTPUT)) for i in range(200)]
    rows = []
    for name in ("count_requests", "count_input", "reserve_max_output", "reserve_and_settle"):
        bucket = TokenBucket(REQUESTS if name == "count_requests" else TOKENS, WINDOW, burst=10 if name == "count_requests" else 10_000)
        accepted: list[tuple[float, float]] = []
        for t, prompt, output in jobs:
            guess = {"count_requests": 1, "count_input": prompt}.get(name, prompt + MAX_OUTPUT)
            if not bucket.allow(t, guess):
                continue
            accepted.append((t, float(prompt + output)))
            if name == "reserve_and_settle":
                bucket.settle(t, guess, prompt + output)
        worst = busiest_window(accepted)
        rows.append({"Limit": "60,000 tokens/min", "Traffic": "mixed_prompts", "Limiter": name, "Accepted": f"{len(accepted)}/{len(jobs)}",
                     "Busiest 60 s": int(worst), "Over the limit by": f"{max(0, round(100 * (worst / TOKENS - 1)))}%"})
    return rows


if __name__ == "__main__":
    bench.main(__file__, "Challenge 07", "Traffic is simulated with a fixed random seed and a simulated clock. The Redis version is covered "
               "by tests, not by this table.", lambda a: request_rows() + token_rows())
