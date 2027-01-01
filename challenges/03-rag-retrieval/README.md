# Challenge 03: RAG retrieval

Four ways to find the right passage for a question: keywords, embeddings, both combined, and both combined with a second look at the best candidates.

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/03-rag-retrieval
make dataset-03     # rebuild the dataset
make bench-03       # mock benchmark -> results/mock-run.{json,md}
```

## Architecture

```mermaid
flowchart LR
    Q[question] --> K[Keyword search<br/>BM25]
    Q --> D[Embedding search]
    K --> F[Reciprocal rank fusion]
    D --> F
    F -->|top 10| R[Re-ranker<br/>how much of the question is covered?]
    R --> T[top 3 go to the model]
```

| Concern | Where it is handled |
|---|---|
| Keyword search | [`bm25.py`](../../shared/llm_lab/bm25.py), shared with Challenge 04 |
| Combining two rankings | [`retrievers.py`](implementation/ragsearch/retrievers.py): uses positions, so the two score scales never need matching |
| Typos | Re-ranker matches each word to its closest word in the passage |
| Codes such as NP-101 and NP-110 | Must match exactly, because they look alike and mean different things |

## Dataset

[`datasets/help_centre/v1.json`](../../datasets/help_centre/v1.json): 36 fictional help passages and 40 questions, 10 of each type: `exact` (contains the code or term), `paraphrase` (few shared words), `typo`, and `lookalike` (another passage is nearly the same). There is no dev/test split because nothing is tuned: the fusion constant is the usual 60.

## Metrics

- **Right passage first / in top 3:** out of all questions in the group.
- **MRR:** mean of 1 / position of the right passage. 1.0 means always first.

## Results

> **Mock run.** The embeddings are hashed letters and words, not a neural model. No live run has been recorded yet.

| Questions | Retriever | Right passage first | Right passage in top 3 | MRR |
|---|---|---|---|---|
| all | keyword | 19/40 | 24/40 | 0.54 |
| all | dense | 30/40 | 33/40 | 0.798 |
| all | hybrid | 29/40 | 34/40 | 0.783 |
| all | hybrid_rerank | 32/40 | 36/40 | 0.842 |
| exact | keyword | 9/10 | 10/10 | 0.95 |
| exact | dense | 9/10 | 10/10 | 0.95 |
| exact | hybrid | 10/10 | 10/10 | 1.0 |
| exact | hybrid_rerank | 10/10 | 10/10 | 1.0 |
| paraphrase | keyword | 1/10 | 2/10 | 0.133 |
| paraphrase | dense | 2/10 | 3/10 | 0.292 |
| paraphrase | hybrid | 2/10 | 4/10 | 0.298 |
| paraphrase | hybrid_rerank | 3/10 | 6/10 | 0.433 |
| typo | keyword | 1/10 | 2/10 | 0.175 |
| typo | dense | 9/10 | 10/10 | 0.95 |
| typo | hybrid | 8/10 | 10/10 | 0.883 |
| typo | hybrid_rerank | 10/10 | 10/10 | 1.0 |
| lookalike | keyword | 8/10 | 10/10 | 0.9 |
| lookalike | dense | 10/10 | 10/10 | 1.0 |
| lookalike | hybrid | 9/10 | 10/10 | 0.95 |
| lookalike | hybrid_rerank | 9/10 | 10/10 | 0.933 |

## Observed in the mock run

1. **Hybrid search alone did not beat embeddings.** It put the right passage first for 29 questions against 30. Averaging in a weak ranking can pull a strong one down: with typos, `dense` got 9 right and `hybrid` 8.
2. **Re-ranking helped most.** `hybrid_rerank` reached 32/40 first and 36/40 in the top 3, the best overall.
3. **No method won everywhere.** On lookalike questions, `dense` got 10/10 and the re-ranker 9/10.
4. **Paraphrases stayed hard.** The best result was 6/10 in the top 3. Nothing here understands meaning.

## Design reasoning (not measured here)

- Look at results per question type before adding a step. The average hides the trade.
- Keyword search is still worth keeping for codes and names that an embedding model has never seen.

## Limits

- 40 questions. A difference of one or two is noise.
- Retrieval only. No model writes an answer, so this does not show whether answers improve.
- The re-ranker is a word-matching rule that stands in for a cross-encoder model.

## Next

- Run with `--embedder openai` and see how far paraphrases move.
- Add a model-based re-ranker and compare its gain with its latency.
