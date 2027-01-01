"""BM25 keyword search, small enough to read in one sitting."""

from __future__ import annotations

import math
import re
from collections import Counter

_TOKEN = re.compile(r"[a-z0-9]+(?:-[0-9]+)?")  # keeps codes like "np-101" together
STOPWORDS = frozenset("a an and are as at be by can do does for from how i in is it my of on or the to was what when which with you your".split())


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS]


class BM25:
    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(t)) for t in texts]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.mean_length = (sum(self.lengths) / len(texts)) if texts else 0.0
        seen_in = Counter(term for d in self.docs for term in d)
        self.idf = {t: math.log(1 + (len(texts) - n + 0.5) / (n + 0.5)) for t, n in seen_in.items()}

    def scores(self, query: str) -> list[float]:
        terms = tokenize(query)
        out = []
        for doc, length in zip(self.docs, self.lengths):
            norm = self.k1 * (1 - self.b + self.b * length / (self.mean_length or 1))
            out.append(sum(self.idf[t] * doc[t] * (self.k1 + 1) / (doc[t] + norm) for t in terms if t in doc))
        return out

    def rank(self, query: str) -> list[int]:
        """Document positions, best first. Documents that share no term with the query are left out."""
        s = self.scores(query)
        return sorted((i for i in range(len(s)) if s[i] > 0), key=lambda i: (-s[i], i))
