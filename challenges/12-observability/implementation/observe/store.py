"""Save spans with SQL. SQLite needs no setup. PostgreSQL uses the same queries."""

from __future__ import annotations

import json

from observe.tracer import Span

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS spans (
        span_id TEXT PRIMARY KEY, trace_id TEXT NOT NULL, parent_id TEXT, name TEXT NOT NULL,
        started DOUBLE PRECISION NOT NULL, duration_ms DOUBLE PRECISION NOT NULL, error TEXT,
        model TEXT, input_tokens BIGINT, output_tokens BIGINT, attributes TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS spans_trace ON spans (trace_id)",
    "CREATE INDEX IF NOT EXISTS spans_started ON spans (started)",
]


class SpanStore:
    def __init__(self, connection, placeholder: str) -> None:
        self.db, self.mark = connection, placeholder
        cur = self.db.cursor()
        for statement in SCHEMA:
            cur.execute(statement)
        self.db.commit()

    @classmethod
    def sqlite(cls, path: str = ":memory:") -> SpanStore:
        import sqlite3

        return cls(sqlite3.connect(path), "?")

    @classmethod
    def postgres(cls, url: str) -> SpanStore:
        import psycopg

        return cls(psycopg.connect(url), "%s")

    def _query(self, sql: str, args: tuple = ()) -> list[tuple]:
        cur = self.db.cursor()
        cur.execute(sql.replace("?", self.mark), args)
        return cur.fetchall()

    def save(self, s: Span) -> None:
        a = s.attributes
        row = (s.span_id, s.trace_id, s.parent_id, s.name, s.started, (s.ended - s.started) * 1000, s.error,
               a.get("model"), a.get("input_tokens"), a.get("output_tokens"), json.dumps(a))
        try:
            self.db.cursor().execute(f"INSERT INTO spans VALUES ({', '.join([self.mark] * len(row))})", row)
            self.db.commit()
        except Exception:
            self.db.rollback()  # PostgreSQL refuses further work on this connection until this is done
            raise

    def trace(self, trace_id: str) -> list[tuple[int, str, float, str | None]]:
        """(depth, name, duration in ms, error), in tree order."""
        rows = self._query("SELECT span_id, parent_id, name, duration_ms, error FROM spans WHERE trace_id = ? ORDER BY started, span_id", (trace_id,))
        children: dict[str | None, list] = {}
        for r in rows:
            children.setdefault(r[1], []).append(r)
        out: list[tuple[int, str, float, str | None]] = []

        def walk(parent: str | None, depth: int) -> None:
            for span_id, _, name, ms, error in children.get(parent, []):
                out.append((depth, name, ms, error))
                walk(span_id, depth + 1)

        walk(None, 0)
        return out

    def usage(self, prices: dict[str, tuple[float, float]], since: float = 0) -> list[dict]:
        """Calls, tokens and cost per model. Prices are (input, output) per million tokens."""
        rows = self._query("SELECT model, COUNT(*), SUM(input_tokens), SUM(output_tokens) FROM spans "
                           "WHERE model IS NOT NULL AND started >= ? GROUP BY model ORDER BY model", (since,))
        out = []
        for model, calls, tokens_in, tokens_out in rows:
            tokens_in, tokens_out = int(tokens_in or 0), int(tokens_out or 0)
            price = prices.get(model)
            cost = None if price is None else (tokens_in * price[0] + tokens_out * price[1]) / 1e6  # unknown is not free
            out.append({"model": model, "calls": calls, "input_tokens": tokens_in, "output_tokens": tokens_out, "cost": cost})
        return out
