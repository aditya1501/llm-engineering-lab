"""Offline: python run_benchmark.py      Live: python run_benchmark.py --embedder openai --tag live-openai"""

from __future__ import annotations

import json

from chunking import chunkers
from llm_lab import bench
from llm_lab.bm25 import BM25
from llm_lab.providers import get_embedder

DATASET = bench.ROOT / "datasets" / "policies" / "v1.json"
SIZES = (200, 400, 800)
CONTEXT_BUDGET = 1000  # characters handed to the model, the same for every strategy


def answerable(evidence: list[str], chunks: list[str]) -> bool:
    return any(all(e.lower() in " ".join(c.split()).lower() for e in evidence) for c in chunks)


def retrieve(index: BM25, chunks: list[str], question: str) -> list[str]:
    """Best chunks that fit in the budget, so small chunks get more slots than large ones."""
    picked, used = [], 0
    for i in index.rank(question):
        if used + len(chunks[i]) > CONTEXT_BUDGET:
            break
        picked.append(chunks[i])
        used += len(chunks[i])
    return picked


def run(a) -> list[dict]:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    embedder = get_embedder(a.embedder)
    strategies = {
        "fixed": chunkers.fixed, "fixed_overlap": chunkers.fixed_overlap, "recursive": chunkers.recursive,
        "semantic": lambda text, size: chunkers.semantic(text, size, embedder), "recursive_headings": chunkers.recursive_headings,
    }
    source_size = sum(len(d) for d in data["documents"].values())
    kinds = ("fact", "two_sentences", "section")
    rows = []
    for size in SIZES:
        for name, split in strategies.items():
            chunks = [c for d in data["documents"].values() for c in split(d, size)]
            index = BM25(chunks)
            ok = {k: 0 for k in kinds}
            for q in data["questions"]:
                ok[q["type"]] += answerable(q["evidence"], retrieve(index, chunks, q["text"]))
            total = {k: sum(q["type"] == k for q in data["questions"]) for k in kinds}
            rows.append({"Chunk size": size, "Strategy": name, "Answerable": f"{sum(ok.values())}/{len(data['questions'])}",
                         "One fact": f"{ok['fact']}/{total['fact']}", "Two sentences": f"{ok['two_sentences']}/{total['two_sentences']}",
                         "Needs its heading": f"{ok['section']}/{total['section']}", "Chunks": len(chunks),
                         "Index size vs source": f"{round(100 * sum(map(len, chunks)) / source_size)}%"})
    return rows


if __name__ == "__main__":
    bench.main(__file__, "Challenge 04", "Retrieval is BM25 and no model writes an answer. `semantic` uses hashed words as embeddings, "
               "so a neural embedding model may split differently.", run, live_flags={"embedder": ("hashing", ["hashing", "openai"])})
