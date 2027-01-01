"""Offline: python run_benchmark.py      Live: python run_benchmark.py --embedder openai --tag live-openai"""

from __future__ import annotations

import json

from llm_lab import bench
from llm_lab.providers import get_embedder
from ragsearch.retrievers import build_all

DATASET = bench.ROOT / "datasets" / "help_centre" / "v1.json"


def evaluate(retriever, questions: list[dict], ids: list[str]) -> dict:
    top1 = top3 = 0
    reciprocal = 0.0
    for q in questions:
        ranked = [ids[i] for i in retriever.rank(q["text"])]
        position = ranked.index(q["answer_id"]) + 1 if q["answer_id"] in ranked else None
        top1 += position == 1
        top3 += position is not None and position <= 3
        reciprocal += 1 / position if position else 0
    return {"Right passage first": f"{top1}/{len(questions)}", "Right passage in top 3": f"{top3}/{len(questions)}",
            "MRR": round(reciprocal / len(questions), 3)}


def run(a) -> list[dict]:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    ids = [p["id"] for p in data["passages"]]
    systems = build_all([p["text"] for p in data["passages"]], get_embedder(a.embedder))
    groups = {"all": data["questions"]}
    for q in data["questions"]:
        groups.setdefault(q["type"], []).append(q)
    return [{"Questions": g, "Retriever": name, **evaluate(r, qs, ids)} for g, qs in groups.items() for name, r in systems.items()]


if __name__ == "__main__":
    bench.main(__file__, "Challenge 03", "The embeddings are hashed letters and words, not a neural model, so `dense` handles "
               "spelling but not meaning. Expect a real embedding model to do better on paraphrases.", run,
               live_flags={"embedder": ("hashing", ["hashing", "openai"])})
