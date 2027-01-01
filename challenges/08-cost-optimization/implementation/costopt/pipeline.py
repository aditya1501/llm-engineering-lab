"""Cost savers that can be combined: a cheaper model, a smaller prompt, and a cache."""

from __future__ import annotations

import re
from dataclasses import dataclass

from llm_lab.bm25 import BM25
from llm_lab.providers import LLMProvider

# Relative prices per token, chosen for this benchmark. Replace them with your provider's price list.
PRICE = {"small": {"in": 1, "out": 4}, "large": {"in": 10, "out": 40}}
PROMPT_VERSION = "v1"
SYSTEM = "Answer from the facts only, as briefly as possible. If the facts are not enough or you are not certain, reply UNSURE."
_HARD = re.compile(r"\b(total|together|sum|both|cheapest|most expensive|difference|more than|less than|compare)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Plan:
    route: str = "large"  # large | small | rules | cascade
    keep_facts: int | None = None  # send only the facts that best match the question
    cache: bool = False


PLANS = {
    "always_large": Plan(),
    "always_small": Plan(route="small"),
    "rules": Plan(route="rules"),
    "cascade": Plan(route="cascade"),
    "large_short_prompt": Plan(keep_facts=4),
    "large_very_short_prompt": Plan(keep_facts=1),
    "large_cache": Plan(cache=True),
    "rules_short_prompt_cache": Plan(route="rules", keep_facts=4, cache=True),
}


def build_prompt(facts: list[str], question: str) -> str:
    return "<facts>\n" + "\n".join(facts) + f"\n</facts>\nQuestion: {question}"


class Pipeline:
    def __init__(self, models: dict[str, LLMProvider], plan: Plan) -> None:
        self.models, self.plan = models, plan
        self.cost = 0
        self.calls = {"small": 0, "large": 0}
        self._cache: dict[tuple[str, tuple[str, ...]], str] = {}

    def _call(self, name: str, prompt: str) -> str:
        r = self.models[name].complete(prompt, SYSTEM, max_tokens=50)
        self.calls[name] += 1
        self.cost += r.input_tokens * PRICE[name]["in"] + r.output_tokens * PRICE[name]["out"]
        return r.text.strip()

    def _shorten(self, facts: list[str], question: str) -> list[str]:
        if self.plan.keep_facts is None:
            return facts
        keep = sorted(BM25(facts).rank(question)[: self.plan.keep_facts])  # original order
        return [facts[i] for i in keep] or facts  # nothing matched, so cutting would be a guess

    def answer(self, facts: list[str], question: str) -> str:
        key = (question, tuple(facts))  # the facts are part of the key: new facts mean a new answer
        if self.plan.cache and key in self._cache:
            return self._cache[key]
        prompt = build_prompt(self._shorten(facts, question), question)
        route = self.plan.route
        if route == "rules":
            route = "large" if _HARD.search(question) else "small"
        if route == "cascade":
            text = self._call("small", prompt)
            if "UNSURE" in text.upper():
                text = self._call("large", prompt)
        else:
            text = self._call(route, prompt)
        if self.plan.cache:
            self._cache[key] = text
        return text
