"""Choose each threshold on the dev topics, then report on the test topics.

Offline: python run_benchmark.py      Live: python run_benchmark.py --embedder openai --tag live-openai
"""

from __future__ import annotations

import json

from llm_lab import bench
from llm_lab.providers import get_embedder
from semcache.cache import AnswerCache
from semcache.stores import MemoryStore

DATASET = bench.ROOT / "datasets" / "cache_stream" / "v1.json"
THRESHOLDS = [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95]


def replay(mode: str, threshold: float, stream: list[dict], embedder) -> dict:
    cache = AnswerCache(mode, embedder, MemoryStore(), threshold)
    truth = {r["question"]: r["answer"] for r in stream}
    hits = wrong = 0
    for row in stream:
        text, hit = cache.answer("all", row["question"], truth.__getitem__)
        hits += hit is not None
        wrong += text != row["answer"]
    return {"requests": len(stream), "hits": hits, "wrong": wrong}


def choose_threshold(mode: str, dev: list[dict], embedder) -> float:
    """Most hits among thresholds with no wrong answer on dev. If all are wrong somewhere, the strictest."""
    safe = [(m["hits"], t) for t in THRESHOLDS if (m := replay(mode, t, dev, embedder))["wrong"] == 0]
    return max(safe)[1] if safe else THRESHOLDS[-1]


def run(a) -> list[dict]:
    stream = json.loads(DATASET.read_text(encoding="utf-8"))["stream"]
    dev, test = ([r for r in stream if r["split"] == s] for s in ("dev", "test"))
    embedder = get_embedder(a.embedder)
    setups = [("off", None, "-"), ("exact", None, "-"), ("semantic", 0.6, "fixed, loose"), ("semantic", 0.8, "fixed, middle")]
    setups += [(m, choose_threshold(m, dev, embedder), "chosen on dev") for m in ("semantic", "guarded")]
    rows = []
    for mode, threshold, source in setups:
        m = replay(mode, threshold or 1.0, test, embedder)
        rows.append({"Cache": mode, "Threshold": threshold, "How it was set": source,
                     "Model calls": f"{m['requests'] - m['hits']}/{m['requests']}", "Calls saved": f"{bench.pct(m['hits'], m['requests'])}%",
                     "Wrong answers served": m["wrong"]})
    return rows


if __name__ == "__main__":
    bench.main(__file__, "Challenge 06", "Similarity comes from hashed words, not a neural model, so the thresholds do not carry over to "
               "a real embedding model. Choose them again on your own data.", run,
               live_flags={"embedder": ("hashing", ["hashing", "openai"])})
