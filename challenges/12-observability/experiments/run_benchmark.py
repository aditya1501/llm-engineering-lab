"""Inject incidents into simulated traffic and see which monitoring setup notices: python run_benchmark.py"""

from __future__ import annotations

import random

from llm_lab import bench
from observe.monitors import Baseline, Monitor, Record

DAYS, REQUESTS, STARTS_AT = 20, 2000, 1000
INCIDENTS = {
    "healthy": "Nothing is wrong. Any alert is a false alarm",
    "provider_errors": "15% of calls fail instead of 1%",
    "slow_model": "Latency goes up by 60%",
    "prompt_growth": "A bug adds old messages, so tokens go up by 80% and latency by 10%",
    "stale_index": "Search returns old pages. Answers are fast and cheap, and 30% are not supported instead of 5%",
    "slow_decline": "Unsupported answers climb from 5% to 30% over 1,000 requests",
}
SETUPS = {
    "errors_only": ({"errors"}, 0.0),
    "errors_latency_tokens": ({"errors", "latency", "tokens"}, 0.0),
    "plus_quality_5%": ({"errors", "latency", "tokens", "quality"}, 0.05),
    "plus_quality_20%": ({"errors", "latency", "tokens", "quality"}, 0.20),
}


def request(rng: random.Random, incident: str, i: int, check_rate: float) -> Record:
    active = i >= STARTS_AT
    error_rate = 0.15 if active and incident == "provider_errors" else 0.01
    latency = rng.lognormvariate(6.8, 0.4) * ({"slow_model": 1.6, "prompt_growth": 1.1}.get(incident, 1) if active else 1)
    tokens = int(rng.uniform(600, 1400) * (1.8 if active and incident == "prompt_growth" else 1))
    unsupported = 0.05
    if active and incident == "stale_index":
        unsupported = 0.30
    if active and incident == "slow_decline":
        unsupported += 0.25 * min(1.0, (i - STARTS_AT) / 1000)
    # draw every number every time, so all setups see exactly the same traffic
    error, supported, checked = rng.random() < error_rate, rng.random() >= unsupported, rng.random() < check_rate
    return Record(error, latency, tokens, supported if checked and not error else None)


def first_alarm(incident: str, day: int, signals: set[str], check_rate: float) -> int | None:
    rng = random.Random(1000 + day)
    baseline = Baseline.learn([request(rng, "healthy", 0, 1.0) for _ in range(2000)])
    monitor = Monitor(baseline, signals)
    for i in range(REQUESTS):
        if monitor.observe(request(rng, incident, i, check_rate)):
            return i
    return None


def run(a) -> list[dict]:
    rows = []
    for incident in INCIDENTS:
        for setup, (signals, check_rate) in SETUPS.items():
            alarms = [first_alarm(incident, d, signals, check_rate) for d in range(DAYS)]
            false = sum(x is not None and (x < STARTS_AT or incident == "healthy") for x in alarms)
            delays = sorted(x - STARTS_AT for x in alarms if x is not None and x >= STARTS_AT and incident != "healthy")
            rows.append({"Incident": incident, "Monitoring": setup, "Noticed": None if incident == "healthy" else f"{len(delays)}/{DAYS}",
                         "Requests until the alert (median)": delays[len(delays) // 2] if delays else None, "False alarms": f"{false}/{DAYS}"})
    return rows


if __name__ == "__main__":
    bench.main(__file__, "Challenge 12", "Traffic and incidents are simulated with fixed seeds, 20 days each. The answer checker is assumed to be "
               "always right, which real ones are not.", run, legend=INCIDENTS)
