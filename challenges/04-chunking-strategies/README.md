# Challenge 04: Chunking strategies

Five ways to split documents, compared at three sizes with the same amount of text handed to the model.

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/04-chunking-strategies
make dataset-04     # rebuild the dataset
make bench-04       # mock benchmark -> results/mock-run.{json,md}
```

## Architecture

```mermaid
flowchart LR
    D[document] --> S{split}
    S --> A[fixed<br/>every N characters]
    S --> B[fixed_overlap<br/>neighbours share 25%]
    S --> C[recursive<br/>paragraphs, then sentences]
    S --> E[semantic<br/>cut where the topic changes]
    S --> H[recursive_headings<br/>heading path on every chunk]
    A & B & C & E & H --> I[BM25, 1,000 characters] --> X{all evidence<br/>in one chunk?}
```

| Concern | Where it is handled |
|---|---|
| Splitting | [`chunkers.py`](implementation/chunking/chunkers.py) |
| Sentences longer than a chunk | `recursive` and `semantic` cut them instead of breaking the size limit |
| Fair comparison | [`run_benchmark.py`](experiments/run_benchmark.py): every strategy gets 1,000 characters of context |

## Dataset

[`datasets/policies/v1.json`](../../datasets/policies/v1.json): 4 fictional policy documents and 28 questions. `fact` questions need one sentence (9), `two_sentences` need two that sit near each other (7), and `section` questions need the heading too (12), because several sections use the same sentence with different values. Nothing is tuned, so there is no dev/test split.

## Metrics

- **Answerable:** all evidence strings are inside one retrieved chunk.
- **Index size vs source:** text stored, including repeats from overlap and headings.

## Results

> **Mock run.** Retrieval is BM25, no model writes an answer, and `semantic` uses hashed words as embeddings. No live run has been recorded yet.

| Chunk size | Strategy | Answerable | One fact | Two sentences | Needs its heading | Chunks | Index size vs source |
|---|---|---|---|---|---|---|---|
| 200 | fixed | 11/28 | 8/9 | 1/7 | 2/12 | 24 | 100% |
| 200 | fixed_overlap | 20/28 | 9/9 | 6/7 | 5/12 | 29 | 129% |
| 200 | recursive | 22/28 | 9/9 | 4/7 | 9/12 | 31 | 99% |
| 200 | semantic | 12/28 | 9/9 | 2/7 | 1/12 | 39 | 98% |
| 200 | recursive_headings | 24/28 | 9/9 | 3/7 | 12/12 | 35 | 114% |
| 400 | fixed | 19/28 | 9/9 | 4/7 | 6/12 | 12 | 100% |
| 400 | fixed_overlap | 28/28 | 9/9 | 7/7 | 12/12 | 16 | 127% |
| 400 | recursive | 27/28 | 9/9 | 7/7 | 11/12 | 15 | 99% |
| 400 | semantic | 16/28 | 9/9 | 6/7 | 1/12 | 30 | 99% |
| 400 | recursive_headings | 28/28 | 9/9 | 7/7 | 12/12 | 21 | 104% |
| 800 | fixed | 24/28 | 9/9 | 4/7 | 11/12 | 8 | 100% |
| 800 | fixed_overlap | 28/28 | 9/9 | 7/7 | 12/12 | 8 | 118% |
| 800 | recursive | 27/28 | 9/9 | 7/7 | 11/12 | 8 | 100% |
| 800 | semantic | 16/28 | 9/9 | 6/7 | 1/12 | 28 | 99% |
| 800 | recursive_headings | 28/28 | 9/9 | 7/7 | 12/12 | 21 | 104% |

## Observed in the mock run

1. **Chunk size mattered as much as the strategy.** Plain fixed chunks went from 11/28 at 200 characters to 24/28 at 800.
2. **Losing the heading was the main failure.** `semantic` answered 1 of 12 heading questions at every size, because it cuts right after headings.
3. **Small chunks need their heading.** At 200 characters, `recursive_headings` was best with 24/28 and the only one to get all 12 heading questions.
4. **Overlap did as well as headings from 400 characters up** (28/28 each). It stored 127% of the source at 400, against 104% for headings.

## Design reasoning (not measured here)

- Start with recursive splitting plus headings when documents have headings. Use overlap when they do not.
- Sophisticated splitting is not automatically better. Check what it separates.

## Limits

- Short, clean documents. From 400 characters up, several strategies reach the ceiling, so this set cannot rank them.
- Evidence split over two retrieved chunks counts as a failure, although a model might still join them.
- No tables, lists or PDFs.

## Next

- Add long documents with tables.
- Run `semantic` with a neural embedding model.
