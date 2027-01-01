"""Scripted judges. Each one has a single known weakness, so we can see which evaluators survive it.

None of them is a model of a real LLM. They read the same prompt a real judge gets.
"""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Callable

_A = re.compile(r"<solution_a>\n(.*?)\n</solution_a>", re.DOTALL)
_B = re.compile(r"<solution_b>\n(.*?)\n</solution_b>", re.DOTALL)


def _solutions(prompt: str) -> tuple[str, str]:
    a, b = _A.search(prompt), _B.search(prompt)
    if not a or not b:
        raise ValueError("prompt has no solution tags")
    return a.group(1), b.group(1)


def _reply(winner: str, reason: str) -> str:
    return json.dumps({"winner": winner, "reason": reason})


def _pick(score_a: float, score_b: float, reason: str) -> str:
    return _reply("tie" if score_a == score_b else "A" if score_a > score_b else "B", reason)


def naming_score(code: str) -> float:
    """Average length of the distinct names a solution assigns to."""
    names = {n.id for n in ast.walk(ast.parse(code)) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    return sum(map(len, names)) / len(names) if names else 0.0


def readability(prompt: str, system: str | None = None) -> str:
    a, b = _solutions(prompt)
    return _pick(naming_score(a), naming_score(b), "clearer names")


def first_position(prompt: str, system: str | None = None) -> str:
    _solutions(prompt)
    return _reply("A", "the first one looks good")


def longest(prompt: str, system: str | None = None) -> str:
    a, b = _solutions(prompt)
    return _pick(len(a), len(b), "more thorough")


def never_json(prompt: str, system: str | None = None) -> str:
    return "Both solutions have merits, and it depends on the context."


JUDGES: dict[str, tuple[Callable[[str, str | None], str], str]] = {
    "readability": (readability, "Prefers longer variable names. Cannot see bugs or slowness"),
    "first_position": (first_position, "Always picks whichever solution is shown first"),
    "longest": (longest, "Always picks the longer solution"),
    "never_json": (never_json, "Never returns the requested JSON"),
}
