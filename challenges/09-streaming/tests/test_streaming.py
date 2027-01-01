import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from llm_lab.virtual_time import run_virtual
from streaming.api import app
from streaming.model import ScriptedModel
from streaming.relay import Event, Stats, guarded_relay, naive_relay


async def collect(events):
    return [e async for e in events]


@pytest.mark.parametrize("relay", [naive_relay, guarded_relay])
def test_all_tokens_arrive_in_order(relay):
    events = run_virtual(collect(relay(ScriptedModel(30).stream(), Stats())))
    assert [e.data for e in events if e.kind == "token"] == [f"t{i} " for i in range(30)]


def test_guarded_always_ends_with_a_status():
    def last(**kw):
        return run_virtual(collect(guarded_relay(ScriptedModel(20, **kw).stream(), Stats())))[-1]

    assert last().kind == "done"
    assert last(fail_at=5) == Event("error", "the model failed")
    assert last(stall_at=5) == Event("error", "the model stopped responding")


def test_tokens_before_a_failure_are_still_delivered():
    events = run_virtual(collect(guarded_relay(ScriptedModel(20, fail_at=5).stream(), Stats())))
    assert sum(e.kind == "token" for e in events) == 5


def test_slow_client_pauses_the_model():
    async def main():
        model, stats = ScriptedModel(500, delay_s=0.001), Stats()
        events = guarded_relay(model.stream(), stats, buffer=4)
        for _ in range(10):
            await events.__anext__()
            await asyncio.sleep(1)
        produced = model.produced
        await events.aclose()
        return produced, stats.peak_buffer

    produced, peak = run_virtual(main())
    assert peak <= 4 and produced <= 10 + 4 + 1


def test_leaving_stops_the_model():
    async def main():
        model = ScriptedModel(1000)
        events = guarded_relay(model.stream(), Stats())
        await events.__anext__()
        await events.aclose()
        before = model.produced
        await asyncio.sleep(60)
        return model, before

    model, before = run_virtual(main())
    assert model.closed and model.produced == before < 5


def test_newlines_stay_inside_one_event():
    text = Event("token", "a\n\nb").sse()
    assert text.count("\n\n") == 1 and json.loads(text.split("data: ")[1])["text"] == "a\n\nb"


def test_endpoint_streams_events():
    r = TestClient(app).get("/stream?tokens=3")
    assert r.headers["content-type"].startswith("text/event-stream")
    assert [b.split("\n")[0] for b in r.text.strip().split("\n\n")] == ["event: token"] * 3 + ["event: done"]
    assert TestClient(app).get("/stream?tokens=0").status_code == 422


def test_endpoint_stops_the_model_when_the_browser_disconnects(monkeypatch):
    model = ScriptedModel(1000, delay_s=0.001)
    monkeypatch.setattr(app.state, "make_model", lambda tokens: model)

    async def main():
        sent, gone = [], asyncio.Event()

        async def receive():
            if not sent:
                sent.append("request")
                return {"type": "http.request", "body": b"", "more_body": False}
            await gone.wait()
            return {"type": "http.disconnect"}

        async def send(message):
            sent.append(message)
            if len(sent) > 6:
                gone.set()

        scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.0"}, "http_version": "1.1", "method": "GET", "path": "/stream",
                 "raw_path": b"/stream", "query_string": b"tokens=1000", "headers": [], "scheme": "http", "server": ("t", 80), "client": ("t", 1)}
        await asyncio.wait_for(app(scope, receive, send), 10)

    asyncio.run(main())
    assert model.closed and model.produced < 100
