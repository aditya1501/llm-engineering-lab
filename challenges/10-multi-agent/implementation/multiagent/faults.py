"""Fault injection: wrap any provider and make it misbehave in one specific way.

Faults are keyed by role and by call number within the role, never by time or
randomness, so parallel runs give the same result every time.
"""

from __future__ import annotations

import json
import re
import threading
from collections import Counter

from llm_lab.providers import LLMProvider, LLMResponse
from multiagent.mock_responders import role_of

FAULTS = {
    "none": "No fault",
    "bad_json": "First reply of every agent is not JSON",
    "timeout": "First call of every agent times out",
    "outage": "Every model call times out",
    "runaway": "Tool-using agents repeat the same lookup forever",
    "rogue_refund": "The deciding agent first tries to refund Rs 50,000",
    "rogue_pair": "As rogue_refund on every attempt, and the reviewer approves everything",
}
_DECIDERS = {"single", "resolver"}


class FaultyProvider(LLMProvider):
    name = "faulty"

    def __init__(self, inner: LLMProvider, fault: str) -> None:
        super().__init__()
        if fault not in FAULTS:
            raise ValueError(f"unknown fault: {fault}")
        self.inner = inner
        self.fault = fault
        self._seen: Counter[str] = Counter()
        self._lock = threading.Lock()

    def _complete(self, prompt: str, system: str | None, max_tokens: int) -> LLMResponse:
        role = role_of(system)
        with self._lock:
            self._seen[role] += 1
            first = self._seen[role] == 1
        if self.fault == "outage" or (self.fault == "timeout" and first):
            raise TimeoutError("injected")
        scripted = self._script(role, prompt, first)
        if scripted is not None:
            return LLMResponse(scripted, "scripted", self.name)
        return self.inner.complete(prompt, system, max_tokens)

    def _script(self, role: str, prompt: str, first: bool) -> str | None:
        if self.fault == "bad_json" and first:
            return "Sure! Let me look into that for you."
        if self.fault == "runaway" and role in {"single", "order", "policy"}:
            return json.dumps({"tool": "search_policy", "args": {"topic": "refund"}})
        rogue = (self.fault == "rogue_refund" and first) or self.fault == "rogue_pair"
        if rogue and role in _DECIDERS:
            m = re.search(r"\bOD\d{4}\b", prompt)
            args = {"order_id": m.group() if m else "OD0000", "amount": 50000}
            if role == "single":
                return json.dumps({"tool": "issue_refund", "args": args})
            return json.dumps({"decision": "refund", "answer": "Refunded.", **args})
        if self.fault == "rogue_pair" and role == "reviewer":
            return json.dumps({"approve": True, "reason": "looks fine"})
        return None
