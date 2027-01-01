# Challenge 02: LLM response evaluation (ranking code)

Five ways to decide which of two code solutions is better, tested against judges with known weaknesses. The question is not "which code is better?" but "which evaluator can you trust?"

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/02-llm-evaluation
make dataset-02     # rebuild datasets/code_ranking/v1.json
make bench-02       # mock benchmark -> results/mock-run.{json,md}
```

Rank your own files for one of the tasks:

```bash
python challenges/02-llm-evaluation/experiments/rank_solutions.py two_sum first.py second.py
```

## Architecture

```mermaid
flowchart LR
    P[two solutions] --> E[Run both<br/>visible, hidden and scale tests]
    E -->|one is correct, or one scales| W[winner, with the failing test as evidence]
    E -->|no difference| J1[Judge: A then B]
    E -->|no difference| J2[Judge: B then A]
    J1 --> C{Same answer?}
    J2 --> C
    C -->|yes| W2[winner]
    C -->|no| T[tie]
```

This is the `hybrid` evaluator. The other four are parts of it used alone:

| Evaluator | How it decides |
|---|---|
| `visible_tests` | Example tests only (baseline) |
| `judge_once` | One question to the judge, one order (baseline) |
| `judge_swapped` | Judge asked in both orders; disagreement is a tie |
| `execution` | Correctness on hidden tests, then a step budget on a large input |
| `hybrid` | `execution` first; `judge_swapped` only when execution ties |

| Concern | Where it is handled |
|---|---|
| Crashes, endless loops, memory | [`execution.py`](implementation/codeeval/execution.py): separate process, timeout, memory limit |
| "Too slow" that is the same on every machine | [`_harness.py`](implementation/codeeval/_harness.py): counts executed lines, not seconds |
| Broken judge replies | [`evaluators.py`](implementation/codeeval/evaluators.py): one retry, then a tie |
| Judge weaknesses | [`mock_responders.py`](implementation/codeeval/mock_responders.py): one scripted weakness per judge |

## Dataset

[`datasets/code_ranking/v1.json`](../../datasets/code_ranking/v1.json): 12 Python tasks with four hand-written solutions each, in a fixed gold order.

1. `clean`: correct, scales, readable
2. `messy`: correct, scales, hard to read
3. `slow`: correct, but too slow on a large input
4. `subtle`: passes the visible tests and fails a hidden one, often with the best comments of the four

That gives 72 pairs. Each is compared in both orders, so 144 comparisons. There is no dev/test split because nothing is tuned.

## Metrics

- **Correct / wrong / tie:** the verdict against the gold order.
- **Buggy code preferred:** `subtle` was ranked above a correct solution.
- **Order flips:** pairs whose verdict changed when the solutions swapped places.
- **Judge calls:** total, including retries.

## Results

> **Mock run.** The judges are scripted, each with one known weakness. The table measures how each evaluator copes with that weakness, not any model. No live run has been recorded yet.

| Judge | Evaluator | Correct | Wrong | Tie | Buggy code preferred | Order flips | Judge calls |
|---|---|---|---|---|---|---|---|
| none | visible_tests | 0/144 | 0 | 144 | 0 | 0/72 | 0 |
| none | execution | 120/144 | 0 | 24 | 0 | 0/72 | 0 |
| readability | judge_once | 46/144 | 96 | 2 | 64 | 0/72 | 144 |
| readability | judge_swapped | 46/144 | 96 | 2 | 64 | 0/72 | 288 |
| readability | hybrid | 144/144 | 0 | 0 | 0 | 0/72 | 48 |
| first_position | judge_once | 72/144 | 72 | 0 | 36 | 72/72 | 144 |
| first_position | judge_swapped | 0/144 | 0 | 144 | 0 | 0/72 | 288 |
| first_position | hybrid | 120/144 | 0 | 24 | 0 | 0/72 | 48 |
| longest | judge_once | 38/144 | 106 | 0 | 66 | 0/72 | 144 |
| longest | judge_swapped | 38/144 | 106 | 0 | 66 | 0/72 | 288 |
| longest | hybrid | 132/144 | 12 | 0 | 0 | 0/72 | 48 |
| never_json | judge_once | 0/144 | 0 | 144 | 0 | 0/72 | 288 |
| never_json | judge_swapped | 0/144 | 0 | 144 | 0 | 0/72 | 576 |
| never_json | hybrid | 120/144 | 0 | 24 | 0 | 0/72 | 96 |

Judges are defined in [`results/mock-run.md`](results/mock-run.md).

## Observed in the mock run

1. **Visible tests decided nothing.** All 48 solutions pass them, including the 12 with bugs.
2. **Asking twice fixed order bias, not other biases.** Swapping turned every `first_position` guess into a tie. It changed nothing for `longest`, which is wrong in the same way in both orders.
3. **Running the code first kept bugs from winning.** `hybrid` never preferred buggy code, with any judge. It also made a third of the judge calls that `judge_once` made with a judge that replies properly.
4. **A bad judge still costs something.** With `longest`, `hybrid` got 12 comparisons wrong, all `clean` against `messy`, where execution has no opinion.

## Trade-offs

- `execution` needs good hidden tests, and writing them is the expensive part.
- `judge_swapped` doubles the calls of `judge_once`, and its ties need a human or another signal.
- A step budget is repeatable, but it cannot see time spent inside built-in functions. The timeout covers that.

## Limits

- The bugs and the hidden tests were written together, so `execution` separating them is expected. Real hidden tests miss bugs.
- The `readability` judge prefers longer names and the `clean` solutions have them, so `hybrid` at 144/144 is by construction and not a quality score.
- `clean` above `messy` is a judgement about style. The other positions are checked by running the code.
- Small, Python only, single functions.
- The child process protects the benchmark from accidents. It is not a security sandbox.

## Next

- Record a live run and measure how strong order and length bias are in a real judge.
- Add solutions written by models, labelled by more than one person.
