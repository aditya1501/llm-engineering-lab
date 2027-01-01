"""Where cached entries live: in memory for tests and benchmarks, or in Redis."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

import numpy as np


@dataclass(frozen=True)
class Entry:
    question: str
    answer: str
    vector: np.ndarray


class Store(Protocol):
    def add(self, scope: str, entry: Entry) -> None: ...
    def entries(self, scope: str) -> list[Entry]: ...


class MemoryStore:
    def __init__(self, ttl_s: float = 3600, clock: Callable[[], float] = time.monotonic) -> None:
        self.ttl_s, self.clock = ttl_s, clock
        self._data: dict[str, dict[str, tuple[float, Entry]]] = {}

    def add(self, scope: str, entry: Entry) -> None:
        self._data.setdefault(scope, {})[entry.question] = (self.clock() + self.ttl_s, entry)

    def entries(self, scope: str) -> list[Entry]:
        now = self.clock()
        live = {q: (t, e) for q, (t, e) in self._data.get(scope, {}).items() if t > now}
        self._data[scope] = live
        return [e for _, e in live.values()]


class RedisStore:
    """One key per entry, so Redis expires each one on its own.

    Lookup reads every entry in the scope. That suits a few thousand entries. Beyond
    that, use a vector index such as the one in Redis Query Engine.
    """

    def __init__(self, client, ttl_s: int = 3600, prefix: str = "semcache") -> None:
        self.client, self.ttl_s, self.prefix = client, ttl_s, prefix

    def _index(self, scope: str) -> str:
        return f"{self.prefix}:{scope}:index"

    def add(self, scope: str, entry: Entry) -> None:
        import hashlib

        key = f"{self.prefix}:{scope}:entry:{hashlib.sha256(entry.question.encode()).hexdigest()}"
        body = json.dumps({"q": entry.question, "a": entry.answer, "v": entry.vector.tolist()})
        with self.client.pipeline(transaction=True) as p:
            p.set(key, body, ex=self.ttl_s)
            p.sadd(self._index(scope), key)
            p.execute()

    def entries(self, scope: str) -> list[Entry]:
        keys = sorted(self.client.smembers(self._index(scope)))
        if not keys:
            return []
        rows = self.client.mget(keys)
        expired = [k for k, row in zip(keys, rows) if row is None]
        if expired:
            self.client.srem(self._index(scope), *expired)
        found = [json.loads(row) for row in rows if row is not None]
        return [Entry(r["q"], r["a"], np.array(r["v"])) for r in found]
