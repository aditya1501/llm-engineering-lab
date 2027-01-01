import os
import random
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from ratelimit.limiters import FixedWindow, SlidingCounter, SlidingLog, TokenBucket
from ratelimit.redis_bucket import RedisTokenBucket


@pytest.mark.parametrize("make", [FixedWindow, SlidingLog, SlidingCounter, TokenBucket])
def test_limit_holds_then_recovers(make):
    limiter = make(3, 10)
    assert [limiter.allow(0) for _ in range(4)] == [True, True, True, False]
    assert limiter.allow(20)


def test_fixed_window_lets_a_double_burst_through():
    w, log = FixedWindow(5, 10), SlidingLog(5, 10)
    times = [9.9] * 5 + [10.0] * 5
    assert sum(w.allow(t) for t in times) == 10
    assert sum(log.allow(t) for t in times) == 5


def test_sliding_log_never_exceeds_the_limit():
    rng = random.Random(1)
    log = SlidingLog(20, 10)
    accepted = [t for t in sorted(rng.uniform(0, 100) for _ in range(1000)) if log.allow(t)]
    assert max(sum(1 for x in accepted if t <= x < t + 10) for t in accepted) <= 20


def test_sliding_counter_forgets_windows_older_than_one():
    c = SlidingCounter(5, 10)
    assert all(c.allow(1) for _ in range(5))
    assert all(c.allow(25) for _ in range(5))


def test_bucket_wait_time_is_exact():
    b = TokenBucket(60, 60, burst=2)
    assert b.allow(0) and b.allow(0)
    wait = b.retry_after(0)
    assert wait == pytest.approx(1)
    assert not b.allow(0.5)
    assert b.allow(wait)
    assert b.retry_after(0, cost=3) == float("inf")


def test_bucket_ignores_a_clock_that_goes_backwards():
    b = TokenBucket(10, 10)
    assert all(b.allow(5) for _ in range(10))
    assert not b.allow(0)
    assert not b.allow(5)


def test_settle_returns_unused_tokens_and_records_debt():
    b = TokenBucket(100, 10)
    assert b.allow(0, 80)
    b.settle(0, reserved=80, actual=30)
    assert b.level == 70
    b.settle(0, reserved=0, actual=90)
    assert b.level == -20 and not b.allow(0, 1)
    assert b.allow(3, 10)


@pytest.fixture
def client():
    url = os.environ.get("REDIS_URL")
    if not url:
        pytest.skip("set REDIS_URL to run the Redis tests")
    import redis

    return redis.Redis.from_url(url)


def test_redis_bucket_is_exact_under_concurrency(client):
    # the refill is so slow that it cannot add a token during the test
    bucket = RedisTokenBucket(client, limit=50, window=1_000_000, prefix=f"test:{uuid.uuid4()}")
    with ThreadPoolExecutor(20) as pool:
        results = list(pool.map(lambda _: bucket.allow("u")[0], range(400)))
    assert sum(results) == 50


def test_redis_bucket_reports_wait_separates_users_and_expires(client):
    prefix = f"test:{uuid.uuid4()}"
    bucket = RedisTokenBucket(client, limit=1, window=100, prefix=prefix)
    assert bucket.allow("a")[0]
    allowed, wait = bucket.allow("a")
    assert not allowed and 90 < wait <= 100
    assert bucket.allow("b")[0]
    assert bucket.allow("a", cost=5) == (False, float("inf"))
    assert 0 < client.ttl(f"{prefix}:a") <= 101
