"""Five client and model behaviours against both relays, on a simulated clock: python run_benchmark.py"""

from __future__ import annotations

import asyncio

from llm_lab import bench
from llm_lab.virtual_time import run_virtual
from streaming.model import ScriptedModel
from streaming.relay import Stats, guarded_relay, naive_relay

GIVE_UP_S = 60  # how long a person waits on a silent screen
SCENARIOS = {
    "fast_client": ({}, {}),
    "slow_client": ({}, {"read_s": 0.1}),
    "client_leaves": ({"tokens": 1000}, {"leave_after": 20}),
    "model_fails": ({"fail_at": 50}, {}),
    "model_stalls": ({"stall_at": 50}, {}),
}


async def simulate(relay, model_args: dict, read_s: float = 0.0, leave_after: int | None = None) -> dict:
    loop = asyncio.get_running_loop()
    model, stats = ScriptedModel(**model_args), Stats()
    events = relay(model.stream(), stats)
    received, ending = 0, "ended without a status"
    while True:
        try:
            event = await asyncio.wait_for(events.__anext__(), GIVE_UP_S)
        except StopAsyncIteration:
            break
        except asyncio.TimeoutError:
            ending = "user gave up waiting"
            break
        if event.kind != "token":
            ending = event.kind
            break
        received += 1
        if received == leave_after:
            ending = "client left"
            break
        if read_s:
            await asyncio.sleep(read_s)
    finished = loop.time()
    await events.aclose()
    await asyncio.sleep(30)  # anything still running now is running for nobody
    for task in asyncio.all_tasks() - {asyncio.current_task()}:
        task.cancel()
    return {"produced": model.produced, "received": received, "peak": stats.peak_buffer, "ending": ending, "seconds": round(finished, 1)}


def run(a) -> list[dict]:
    rows = []
    for scenario, (model_args, client_args) in SCENARIOS.items():
        for name, relay in (("naive", naive_relay), ("guarded", guarded_relay)):
            r = run_virtual(simulate(relay, model_args, **client_args))
            rows.append({"Scenario": scenario, "Relay": name, "Tokens produced": r["produced"], "Tokens received": r["received"],
                         "Wasted": r["produced"] - r["received"], "Largest buffer": r["peak"], "How it ended for the client": r["ending"],
                         "Seconds until it ended": r["seconds"]})
    return rows


if __name__ == "__main__":
    bench.main(__file__, "Challenge 09", "The model and the clients are scripted and time is simulated. This measures the relay, not a "
               "real network or provider.", run)
