# Challenge 06: Semantic caching

Reuse an earlier answer when a new question means the same thing, and count how often that serves the wrong answer.

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/06-semantic-caching
make dataset-06     # rebuild the dataset
make bench-06       # mock benchmark -> results/mock-run.{json,md}
```

The Redis tests need a server: `make services`, then `REDIS_URL=redis://localhost:6379/0 pytest challenges/06-semantic-caching`.

## Architecture

```mermaid
flowchart LR
    Q[question] --> E{same text?}
    E -->|yes| H[cached answer]
    E -->|no| S{similar enough?}
    S -->|no| M[call the model and store]
    S -->|yes| G{numbers, negation<br/>or opposites differ?}
    G -->|no| H
    G -->|yes| M
```

| Concern | Where it is handled |
|---|---|
| Lookup and conflict check | [`cache.py`](implementation/semcache/cache.py) |
| Storage and expiry | [`stores.py`](implementation/semcache/stores.py): in memory, or Redis with one expiring key per entry |
| Keeping users apart | Every call takes a `scope`. Entries are only compared within it |
| Failed model calls | Never cached |

## Dataset

[`datasets/cache_stream/v1.json`](../../datasets/cache_stream/v1.json): 24 topics, 12 for choosing thresholds and 12 for reporting. Each has a question, a near miss with a different answer, two rewordings and an exact repeat, in that order. That is far more near misses than normal traffic has.

## Metrics

- **Model calls / calls saved:** on the 60 test requests.
- **Wrong answers served:** the cache returned the answer to a different question.

## Results

> **Mock run.** Similarity comes from hashed words, not a neural model. No live run has been recorded yet.

| Cache | Threshold | How it was set | Model calls | Calls saved | Wrong answers served |
|---|---|---|---|---|---|
| off | n/a | - | 60/60 | 0.0% | 0 |
| exact | n/a | - | 47/60 | 21.7% | 0 |
| semantic | 0.6 | fixed, loose | 15/60 | 75.0% | 11 |
| semantic | 0.8 | fixed, middle | 26/60 | 56.7% | 6 |
| semantic | 0.95 | chosen on dev | 47/60 | 21.7% | 0 |
| guarded | 0.85 | chosen on dev | 38/60 | 36.7% | 1 |

## Observed in the mock run

1. **The biggest savings came with the most wrong answers.** A loose threshold of 0.6 saved 75% of calls and served 11 wrong answers in 60 requests.
2. **Without a guard, a safe threshold saved nothing extra.** The threshold chosen on dev (0.95) saved 21.7%, the same as exact matching.
3. **The guard allowed a lower threshold.** It saved 36.7%, but still served 1 wrong answer that the dev topics gave no warning of.

## Design reasoning (not measured here)

- Start with an exact cache. It is free of this risk and already useful.
- Use semantic caching for general questions, not for account data or anything where a wrong answer is costly.

## Limits

- The guard knows ten pairs of opposites and the dataset contains most of them. Real language has many more, so expect a smaller gain.
- The Redis store compares against every entry in a scope, which suits a few thousand. Larger caches need a vector index.
- Thresholds do not carry over to another embedding model.

## Next

- Choose thresholds again with a neural embedding model.
- Measure on real traffic, where repeats and near misses have their natural frequency.
