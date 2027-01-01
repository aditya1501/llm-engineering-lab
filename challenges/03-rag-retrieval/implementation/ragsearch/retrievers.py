"""Four retrievers with one interface: rank(query) returns passage positions, best first."""

from __future__ import annotations

import numpy as np

from llm_lab.bm25 import BM25, tokenize
from llm_lab.providers import EmbeddingProvider


class KeywordRetriever:
    def __init__(self, passages: list[str]) -> None:
        self.index = BM25(passages)

    def rank(self, query: str) -> list[int]:
        return self.index.rank(query)


class DenseRetriever:
    def __init__(self, passages: list[str], embedder: EmbeddingProvider) -> None:
        self.embedder = embedder
        self.vectors = embedder.embed(passages)

    def rank(self, query: str) -> list[int]:
        # rounding keeps the order identical across platforms when two scores differ only by noise
        sims = np.round(self.vectors @ self.embedder.embed([query])[0], 9)
        return sorted(range(len(sims)), key=lambda i: (-sims[i], i))


class HybridRetriever:
    """Reciprocal rank fusion. It uses positions, not scores, so the two scales never need matching."""

    def __init__(self, retrievers: list, k: int = 60, depth: int = 20) -> None:
        self.retrievers, self.k, self.depth = retrievers, k, depth

    def rank(self, query: str) -> list[int]:
        fused: dict[int, float] = {}
        for r in self.retrievers:
            for position, doc in enumerate(r.rank(query)[: self.depth], 1):
                fused[doc] = fused.get(doc, 0.0) + 1 / (self.k + position)
        return sorted(fused, key=lambda d: (-round(fused[d], 12), d))


def _trigrams(word: str) -> set[str]:
    padded = f"#{word}#"
    return {padded[i:i + 3] for i in range(len(padded) - 2)}


def _similarity(a: str, b: str) -> float:
    if any(c.isdigit() for c in a + b):
        return float(a == b)  # NP-101 and NP-110 look alike and mean different things
    x, y = _trigrams(a), _trigrams(b)
    return 2 * len(x & y) / (len(x) + len(y))


class RerankedRetriever:
    """Re-score the best candidates with a slower check: how much of the query does the passage cover?

    Each query word is matched to its closest word in the passage, so typos still
    count. Rare words weigh more. This stands in for a cross-encoder model.
    """

    def __init__(self, first_stage, passages: list[str], depth: int = 10) -> None:
        self.first_stage, self.depth = first_stage, depth
        self.words = [set(tokenize(p)) for p in passages]
        self.idf = BM25(passages).idf
        self.unseen_idf = max(self.idf.values())

    def coverage(self, query: str, doc: int) -> float:
        terms = tokenize(query)
        weights = [self.idf.get(t, self.unseen_idf) for t in terms]
        best = [max((_similarity(t, w) for w in self.words[doc]), default=0.0) for t in terms]
        return sum(w * s for w, s in zip(weights, best)) / (sum(weights) or 1)

    def rank(self, query: str) -> list[int]:
        candidates = self.first_stage.rank(query)
        head = candidates[: self.depth]
        scores = {d: round(self.coverage(query, d), 9) for d in head}
        return sorted(head, key=lambda d: (-scores[d], head.index(d))) + candidates[self.depth:]


def build_all(passages: list[str], embedder: EmbeddingProvider) -> dict:
    keyword, dense = KeywordRetriever(passages), DenseRetriever(passages, embedder)
    hybrid = HybridRetriever([keyword, dense])
    return {"keyword": keyword, "dense": dense, "hybrid": hybrid, "hybrid_rerank": RerankedRetriever(hybrid, passages)}
