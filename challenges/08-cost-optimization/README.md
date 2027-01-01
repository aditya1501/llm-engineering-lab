# Challenge 08: Cost optimisation

Model routing, shorter prompts and caching, alone and combined, with the wrong answers counted next to the savings.

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/08-cost-optimization
make dataset-08     # rebuild the dataset
make bench-08       # mock benchmark -> results/mock-run.{json,md}
```

## Architecture

```mermaid
flowchart LR
    Q[question] --> C{cached for<br/>these facts?}
    C -->|yes| A[answer]
    C -->|no| S[keep the facts that match]
    S --> R{route}
    R -->|rules: looks simple| SM[small model]
    R -->|rules: looks hard| LG[large model]
    R -->|cascade| SM
    SM -->|cascade: UNSURE| LG
    SM --> A
    LG --> A
```

| Concern | Where it is handled |
|---|---|
| Plans and prices | [`pipeline.py`](implementation/costopt/pipeline.py): replace `PRICE` with your provider's price list |
| Outdated cache entries | The facts are part of the cache key, so a changed price is a new entry |
| Prompt cut too far | When no fact matches the question, all facts are kept |
| Model weaknesses | [`mock_responders.py`](implementation/costopt/mock_responders.py) |

## Dataset

[`datasets/shop_questions/v1.json`](../../datasets/shop_questions/v1.json): 90 price questions over 20 facts: 20 about one item, 20 about two, 10 sums that no word in the question gives away, 10 about three items, and 30 repeats. Generated with a fixed seed. Nothing is tuned, so there is no dev/test split.

## Metrics

- **Correct / confidently wrong / unsure:** checked against the exact answer.
- **Cost vs always_large:** input and output tokens at made-up prices, where the large model costs 10 times the small one.

## Results

> **Mock run.** Both models are scripted and the prices are made up. No live run has been recorded yet.

| Plan | Correct | Confidently wrong | Unsure | Cost vs always_large | Large calls | Small calls |
|---|---|---|---|---|---|---|
| always_large | 90/90 | 0 | 0 | 100.0% | 90 | 0 |
| always_small | 41/90 | 34 | 15 | 10.0% | 0 | 90 |
| rules | 85/90 | 5 | 0 | 54.8% | 44 | 46 |
| cascade | 56/90 | 34 | 0 | 27.2% | 15 | 90 |
| large_short_prompt | 90/90 | 0 | 0 | 35.8% | 90 | 0 |
| large_very_short_prompt | 30/90 | 0 | 60 | 30.0% | 90 | 0 |
| large_cache | 90/90 | 0 | 0 | 65.6% | 59 | 0 |
| rules_short_prompt_cache | 85/90 | 5 | 0 | 13.6% | 29 | 30 |

## Observed in the mock run

1. **Shorter prompts were the safest saving.** Keeping the 4 best facts cut cost to 35.8% with no wrong answers. Keeping only 1 broke 60 answers and saved little more.
2. **The cascade was cheap and wrong.** It escalates only when the small model admits doubt. The small model was confidently wrong 34 times, and all 34 went through.
3. **Rules missed what they could not see.** Questions such as "Is Rs 900 enough for the kettle and the bag?" need a sum but contain no word that says so. They went to the small model, and 5 answers were wrong.
4. **Combining everything cost 13.6%** and kept the same 5 errors as the rules. Savings add up, and so do the risks.

## Design reasoning (not measured here)

- A cascade needs a check that does not rely on the small model's own confidence.
- Try prompt trimming and exact caching first. They do not change which model answers.

## Limits

- The small model's weakness is scripted. Real small models fail in less tidy ways, so measure yours first.
- A third of the questions are repeats, which favours the cache.
- Prices are relative and ignore provider discounts for cached prompts.

## Next

- Run with two real models and real prices.
- Add a verifier to the cascade.
