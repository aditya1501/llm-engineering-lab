"""Two scripted models that answer price questions from the facts in the prompt.

`large` is always right when the facts are there. `small` is right about one item, admits
it is unsure when three or more items are involved, and is confidently wrong about two.
The last case is the one that matters: a cascade cannot see it.
"""

from __future__ import annotations

import re

_FACT = re.compile(r"^(?:The )?(.+?) costs Rs (\d+)\.$", re.MULTILINE | re.IGNORECASE)


def _read(prompt: str) -> tuple[str, dict[str, int]]:
    facts, question = prompt.split("\nQuestion: ", 1)
    prices = {m.group(1).lower(): int(m.group(2)) for m in _FACT.finditer(facts)}
    q = question.lower()
    wanted = re.findall(r"\[(.+?)\]", q)
    return q, {w: prices.get(w, -1) for w in wanted}


def _solve(q: str, items: dict[str, int]) -> str:
    if not items or -1 in items.values():
        return "UNSURE"
    values = list(items.values())
    if budget := re.search(r"rs (\d+) enough", q):
        return "yes" if sum(values) <= int(budget.group(1)) else "no"
    if "cheapest" in q:
        return min(items, key=items.__getitem__)
    if "difference" in q:
        return str(max(values) - min(values))
    return str(sum(values))


def large(prompt: str, system: str | None = None) -> str:
    return _solve(*_read(prompt))


def small(prompt: str, system: str | None = None) -> str:
    q, items = _read(prompt)
    if len(items) >= 3:
        return "UNSURE"
    return _solve(q, dict(list(items.items())[:1]))
