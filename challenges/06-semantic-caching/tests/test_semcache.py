import os
import uuid

import pytest

from llm_lab.providers import HashingEmbedder
from semcache.cache import AnswerCache, conflict
from semcache.stores import MemoryStore, RedisStore


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture(params=["memory", "redis"])
def store(request):
    if request.param == "memory":
        yield MemoryStore()
        return
    url = os.environ.get("REDIS_URL")
    if not url:
        pytest.skip("set REDIS_URL to run the Redis tests")
    import redis

    client = redis.Redis.from_url(url)
    prefix = f"test:{uuid.uuid4()}"
    yield RedisStore(client, prefix=prefix)
    for key in client.scan_iter(f"{prefix}*"):
        client.delete(key)


def cache(store, mode="guarded", threshold=0.6):
    return AnswerCache(mode, HashingEmbedder(), store, threshold)


def test_second_call_is_served_from_the_store(store):
    c, calls = cache(store), []
    for q in ("How do I block my card?", "how can I block my card"):
        assert c.answer("u1", q, lambda q: calls.append(q) or "Tap Block")[0] == "Tap Block"
    assert len(calls) == 1


def test_scopes_do_not_share_answers(store):
    c = cache(store)
    c.answer("asha", "What is my balance?", lambda q: "Rs 10")
    assert c.answer("ravi", "What is my balance?", lambda q: "Rs 99")[0] == "Rs 99"


def test_guard_stops_the_opposite_question(store):
    for mode, expected in (("semantic", "block"), ("guarded", "unblock")):
        c = cache(store, mode)
        c.answer(mode, "How do I block my card?", lambda q: "block")
        assert c.answer(mode, "How do I unblock my card?", lambda q: "unblock")[0] == expected


def test_failed_model_call_is_not_cached(store):
    def fail(q):
        raise TimeoutError

    c = cache(store)
    with pytest.raises(TimeoutError):
        c.answer("u", "q one", fail)
    assert c.lookup("u", "q one") is None


def test_memory_entries_expire():
    clock = Clock()
    c = cache(MemoryStore(ttl_s=10, clock=clock))
    c.answer("u", "hello there", lambda q: "hi")
    clock.now = 9
    assert c.lookup("u", "hello there")
    clock.now = 10
    assert c.lookup("u", "hello there") is None


def test_redis_entries_expire_and_leave_the_index():
    url = os.environ.get("REDIS_URL")
    if not url:
        pytest.skip("set REDIS_URL to run the Redis tests")
    import redis

    client = redis.Redis.from_url(url)
    s = RedisStore(client, prefix=f"test:{uuid.uuid4()}")
    c = cache(s)
    c.answer("u", "hello there", lambda q: "hi")
    (key,) = client.smembers(s._index("u"))
    assert 0 < client.ttl(key) <= 3600
    client.delete(key)
    assert c.lookup("u", "hello there") is None
    assert client.scard(s._index("u")) == 0


@pytest.mark.parametrize("a, b, expected", [
    ("limit for 1 day", "limit for 7 days", "different numbers"),
    ("travel with a pass", "travel without a pass", "one is negated"),
    ("buy gold", "sell gold", "buy against sell"),
    ("how do I buy gold", "how can I buy gold", ""),
    ("buy or sell gold", "sell or buy gold", ""),
])
def test_conflicts(a, b, expected):
    assert conflict(a, b) == expected


def test_unknown_mode():
    with pytest.raises(ValueError):
        cache(MemoryStore(), "fuzzy")
