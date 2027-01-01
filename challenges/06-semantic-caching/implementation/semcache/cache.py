"""Exact and semantic caches in front of an LLM call."""

from __future__ import annotations

import re
from collections.abc import Callable

from llm_lab.providers import EmbeddingProvider
from semcache.stores import Entry, Store

_WORD = re.compile(r"[a-z0-9]+")
# Words that flip the meaning while barely moving the embedding.
OPPOSITES = [("block", "unblock"), ("start", "stop"), ("open", "close"), ("buy", "sell"), ("increase", "decrease"),
             ("enable", "disable"), ("credit", "debit"), ("send", "receive"), ("add", "remove"), ("before", "after")]
NEGATIONS = {"not", "no", "never", "without", "cannot", "can't", "don't", "won't"}


def normalise(question: str) -> str:
    return " ".join(_WORD.findall(question.lower()))


def conflict(a: str, b: str) -> str:
    """A reason why two similar questions must not share an answer, or an empty string."""
    x, y = set(_WORD.findall(a.lower())), set(_WORD.findall(b.lower()))
    if {w for w in x if any(c.isdigit() for c in w)} != {w for w in y if any(c.isdigit() for c in w)}:
        return "different numbers"
    if bool(NEGATIONS & set(a.lower().split())) != bool(NEGATIONS & set(b.lower().split())):
        return "one is negated"
    for p, q in OPPOSITES:
        if (p in x and q in y and p not in y) or (q in x and p in y and q not in y):
            return f"{p} against {q}"
    return ""


class AnswerCache:
    """mode: "off", "exact", "semantic" or "guarded" (semantic plus the conflict check).

    `scope` keeps users or tenants apart. Never share a scope between people whose
    answers can differ.
    """

    def __init__(self, mode: str, embedder: EmbeddingProvider, store: Store, threshold: float = 0.9) -> None:
        if mode not in {"off", "exact", "semantic", "guarded"}:
            raise ValueError(f"unknown mode: {mode}")
        self.mode, self.embedder, self.store, self.threshold = mode, embedder, store, threshold

    def lookup(self, scope: str, question: str) -> Entry | None:
        if self.mode == "off":
            return None
        entries = self.store.entries(scope)
        same = [e for e in entries if normalise(e.question) == normalise(question)]
        if same or self.mode == "exact" or not entries:
            return same[0] if same else None
        v = self.embedder.embed([question])[0]
        scored = sorted(((round(float(v @ e.vector), 9), e) for e in entries), key=lambda x: (-x[0], x[1].question))
        for similarity, entry in scored:
            if similarity < self.threshold:
                return None
            if self.mode == "semantic" or not conflict(question, entry.question):
                return entry
        return None

    def answer(self, scope: str, question: str, call_model: Callable[[str], str]) -> tuple[str, Entry | None]:
        hit = self.lookup(scope, question)
        if hit:
            return hit.answer, hit
        text = call_model(question)  # an exception here leaves the cache untouched
        if self.mode != "off":
            self.store.add(scope, Entry(question, text, self.embedder.embed([question])[0]))
        return text, None
