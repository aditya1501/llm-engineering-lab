import asyncio
import os

import pytest

from observe.monitors import Baseline, Monitor, Record, rate_is_unusual
from observe.store import SpanStore
from observe.tracer import Tracer, redact


class Clock:
    now = 100.0

    def __call__(self):
        self.now += 1
        return self.now


@pytest.fixture(params=["sqlite", "postgres"])
def store(request):
    if request.param == "sqlite":
        yield SpanStore.sqlite()
        return
    url = os.environ.get("POSTGRES_URL")
    if not url:
        pytest.skip("set POSTGRES_URL to run the PostgreSQL tests")
    import psycopg

    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute("DROP SCHEMA IF EXISTS lab_test CASCADE")
        admin.execute("CREATE SCHEMA lab_test")
    s = SpanStore.postgres(f"{url}{'&' if '?' in url else '?'}options=-csearch_path%3Dlab_test")
    yield s
    s.db.close()


def test_trace_is_saved_as_a_tree(store):
    tracer = Tracer(store.save, Clock())
    with tracer.span("request") as root:
        with tracer.span("search"):
            pass
        with pytest.raises(TimeoutError), tracer.span("model"):
            raise TimeoutError
    tree = store.trace(root.trace_id)
    assert [(d, n, e) for d, n, _, e in tree] == [(0, "request", None), (1, "search", None), (1, "model", "TimeoutError")]
    assert tree[1][2] == pytest.approx(1000)


def test_usage_and_cost_per_model(store):
    tracer = Tracer(store.save, Clock())
    for model, tokens in (("big", 1000), ("big", 3000), ("new", 10)):
        with tracer.span("model", model=model, input_tokens=tokens, output_tokens=100):
            pass
    big, new = store.usage({"big": (5.0, 20.0)})
    assert (big["calls"], big["input_tokens"], big["output_tokens"]) == (2, 4000, 200)
    assert big["cost"] == pytest.approx((4000 * 5 + 200 * 20) / 1e6)
    assert new["cost"] is None  # an unknown price must not look free


def test_store_still_works_after_a_failed_insert(store):
    tracer = Tracer(store.save, Clock())
    with tracer.span("first") as s:
        pass
    with pytest.raises(Exception):  # noqa: B017 - the driver decides the type
        store.save(s)  # same primary key
    with tracer.span("second") as t:
        pass
    assert len(store.trace(t.trace_id)) == 1


def test_parallel_tasks_keep_their_own_parents():
    spans = []
    tracer = Tracer(spans.append)

    async def request(i):
        with tracer.span("request", n=i):
            await asyncio.sleep(0)
            with tracer.span("child", n=i):
                await asyncio.sleep(0)

    async def main():
        await asyncio.gather(*(request(i) for i in range(5)))

    asyncio.run(main())
    roots = {s.span_id: s for s in spans if s.name == "request"}
    children = [s for s in spans if s.name == "child"]
    assert len({s.trace_id for s in roots.values()}) == 5
    assert all(roots[c.parent_id].attributes["n"] == c.attributes["n"] for c in children)


def test_broken_exporter_does_not_break_the_request():
    def broken(span):
        raise OSError

    tracer = Tracer(broken)
    with tracer.span("request"):
        answer = 42
    assert answer == 42 and tracer.dropped == 1


def test_personal_data_is_removed():
    text = redact("Call 9876543210 or +91 9876543210, mail asha.r@mail.example, card 4111 1111 1111 1111")
    assert text == "Call <phone> or <phone>, mail <email>, card <card>"
    assert redact("Order 12345 for Rs 2,000 on 2026-12-01") == "Order 12345 for Rs 2,000 on 2026-12-01"


GOOD = Record(False, 100, 1000, True)
BASE = Baseline(0.01, 100, 1000, 0.95)


def feed(monitor, record, n):
    alarms = []
    for _ in range(n):
        alarms = monitor.observe(record)
    return alarms


def test_monitor_names_the_signal_that_moved():
    everything = {"errors", "latency", "tokens", "quality"}
    for bad, name in ((Record(True, 100, 1000), "errors"), (Record(False, 200, 1000), "latency"), (Record(False, 100, 2000), "tokens"),
                      (Record(False, 100, 1000, False), "quality")):
        m = Monitor(BASE, everything)
        assert feed(m, GOOD, 200) == []
        assert feed(m, bad, 100) == [name]


def test_disabled_signals_stay_silent():
    assert feed(Monitor(BASE, {"errors"}), Record(False, 900, 9000, False), 200) == []


def test_one_error_on_a_spotless_baseline_is_not_an_alarm():
    assert not rate_is_unusual(1, 100, 0.0)
    assert rate_is_unusual(10, 100, 0.0)


def test_baseline_needs_checked_answers():
    with pytest.raises(ValueError):
        Baseline.learn([Record(False, 1, 1)])
