"""Five ways to decide which of two solutions is better. All return "A", "B" or "tie"."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache

from codeeval.execution import TestResult, run_tests
from codeeval.prompts import SYSTEM, compare_prompt
from llm_lab.parsing import ParseError, extract_json
from llm_lab.providers import LLMProvider

FLIP = {"A": "B", "B": "A", "tie": "tie"}
EVALUATORS = ("visible_tests", "judge_once", "judge_swapped", "execution", "hybrid")


@dataclass(frozen=True)
class Report:
    """What running a solution told us. Correctness is compared first, then scale."""

    visible: tuple[TestResult, ...]
    hidden: tuple[TestResult, ...]
    scale: tuple[TestResult, ...]

    @staticmethod
    def _passed(results: tuple[TestResult, ...]) -> bool:
        return all(r.status == "pass" for r in results)

    @property
    def visible_ok(self) -> bool:
        return self._passed(self.visible)

    @property
    def correct(self) -> bool:
        return self.visible_ok and self._passed(self.hidden)

    @property
    def scales(self) -> bool:
        return self._passed(self.scale)

    @property
    def key(self) -> tuple[bool, bool]:
        # A wrong answer that arrives quickly earns nothing for being quick.
        return self.correct, self.correct and self.scales

    def explain(self) -> str:
        for label, results in (("visible", self.visible), ("hidden", self.hidden), ("scale", self.scale)):
            for i, r in enumerate(results, 1):
                if r.status != "pass":
                    return f"{label} test {i}: {r.detail}"
        return "passes every test"


@cache
def _run(code: str, function: str, tests_json: str, budget: int) -> tuple[TestResult, ...]:
    return tuple(run_tests(code, function, json.loads(tests_json), budget))


def inspect(task: dict, code: str) -> Report:
    """Run every test once per solution. Results are cached because each solution appears in several pairs."""
    groups = [task["visible_tests"], task["hidden_tests"], task["scale_tests"]]
    results = _run(code, task["function"], json.dumps(sum(groups, [])), task["step_budget"])
    v, h = len(groups[0]), len(groups[1])
    return Report(results[:v], results[v:v + h], results[v + h:])


def _better(a, b) -> str:
    return "tie" if a == b else "A" if a > b else "B"


def judge_once(llm: LLMProvider, task: dict, a: str, b: str, attempts: int = 2) -> str:
    """One question in one order. A judge that never returns usable JSON counts as a tie."""
    for _ in range(attempts):
        try:
            winner = extract_json(llm.complete(compare_prompt(task["prompt"], a, b), SYSTEM).text).get("winner")
        except ParseError:
            continue
        if isinstance(winner, str) and winner in FLIP:
            return winner
    return "tie"


def judge_swapped(llm: LLMProvider, task: dict, a: str, b: str) -> str:
    """Ask in both orders. Only a verdict that survives the swap counts."""
    first, second = judge_once(llm, task, a, b), FLIP[judge_once(llm, task, b, a)]
    return first if first == second else "tie"


def compare(evaluator: str, llm: LLMProvider, task: dict, a: str, b: str) -> str:
    if evaluator == "visible_tests":
        return _better(inspect(task, a).visible_ok, inspect(task, b).visible_ok)
    if evaluator == "judge_once":
        return judge_once(llm, task, a, b)
    if evaluator == "judge_swapped":
        return judge_swapped(llm, task, a, b)
    if evaluator in ("execution", "hybrid"):
        verdict = _better(inspect(task, a).key, inspect(task, b).key)
        # Evidence first. Opinion only decides what running the code could not.
        return judge_swapped(llm, task, a, b) if verdict == "tie" and evaluator == "hybrid" else verdict
    raise ValueError(f"unknown evaluator: {evaluator}")
