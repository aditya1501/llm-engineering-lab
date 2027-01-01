# Challenge 12: Observability

Trace every request, count what it cost, and find out which monitoring notices which incident.

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/12-observability
make bench-12       # mock benchmark -> results/mock-run.{json,md}
```

The PostgreSQL tests need a server: `make services`, then `POSTGRES_URL=postgresql://lab:lab@localhost:5432/lab pytest challenges/12-observability`.

## Architecture

```mermaid
flowchart LR
    R[request] --> T[Tracer<br/>nested spans]
    T -->|remove emails, phones, cards| S[(SQLite or PostgreSQL)]
    S --> V[trace tree]
    S --> C[cost per model]
    R -->|a sample| J[check the answer]
    R --> M[Monitor<br/>last 100 requests vs baseline]
    J --> M
    M --> A[alert that names the signal]
```

| Concern | Where it is handled |
|---|---|
| Spans across async tasks | [`tracer.py`](implementation/observe/tracer.py): context variables, so parallel requests do not mix |
| Personal data | [`tracer.py`](implementation/observe/tracer.py): removed before anything is saved |
| A broken trace store | The user's request still succeeds, and lost spans are counted |
| Storage and cost | [`store.py`](implementation/observe/store.py): the same SQL for SQLite and PostgreSQL |
| Alerts | [`monitors.py`](implementation/observe/monitors.py) |

## Simulation

Each simulated day has 2,000 requests, and the incident starts at request 1,000. There are 20 days for each of 5 incidents, plus 20 healthy days. They are described in [`results/mock-run.md`](results/mock-run.md). Every monitoring setup sees the same traffic. Setups with `quality` check 5% or 20% of the answers.

## Metrics

- **Noticed:** days on which an alert came after the incident started.
- **Requests until the alert:** median over those days.
- **False alarms:** days with an alert before the incident, or on a healthy day.

## Results

> **Mock run.** Traffic and incidents are simulated, and the answer checker is assumed to be always right. No live run has been recorded yet.

| Incident | Monitoring | Noticed | Requests until the alert (median) | False alarms |
|---|---|---|---|---|
| healthy | errors_only | n/a | n/a | 0/20 |
| healthy | errors_latency_tokens | n/a | n/a | 0/20 |
| healthy | plus_quality_5% | n/a | n/a | 0/20 |
| healthy | plus_quality_20% | n/a | n/a | 1/20 |
| provider_errors | errors_only | 20/20 | 24 | 0/20 |
| provider_errors | errors_latency_tokens | 20/20 | 24 | 0/20 |
| provider_errors | plus_quality_5% | 20/20 | 24 | 0/20 |
| provider_errors | plus_quality_20% | 20/20 | 24 | 0/20 |
| slow_model | errors_only | 0/20 | n/a | 0/20 |
| slow_model | errors_latency_tokens | 20/20 | 46 | 0/20 |
| slow_model | plus_quality_5% | 20/20 | 46 | 0/20 |
| slow_model | plus_quality_20% | 20/20 | 46 | 0/20 |
| prompt_growth | errors_only | 0/20 | n/a | 0/20 |
| prompt_growth | errors_latency_tokens | 20/20 | 38 | 0/20 |
| prompt_growth | plus_quality_5% | 20/20 | 38 | 0/20 |
| prompt_growth | plus_quality_20% | 20/20 | 38 | 0/20 |
| stale_index | errors_only | 0/20 | n/a | 0/20 |
| stale_index | errors_latency_tokens | 0/20 | n/a | 0/20 |
| stale_index | plus_quality_5% | 20/20 | 458 | 0/20 |
| stale_index | plus_quality_20% | 20/20 | 123 | 0/20 |
| slow_decline | errors_only | 0/20 | n/a | 0/20 |
| slow_decline | errors_latency_tokens | 0/20 | n/a | 0/20 |
| slow_decline | plus_quality_5% | 8/20 | 805 | 0/20 |
| slow_decline | plus_quality_20% | 20/20 | 611 | 0/20 |

## Observed in the mock run

1. **Errors, latency and tokens never noticed wrong answers.** They caught 0 of 20 days for both quality incidents.
2. **Checking a sample did.** With 20% checked, the stale index was noticed on all 20 days, after a median of 123 requests.
3. **A smaller sample was slower and missed gradual problems.** With 5% checked, the stale index took 458 requests, and the slow decline was noticed on only 8 of 20 days.
4. **Checking more brought a false alarm:** 1 in 20 healthy days with 20%, none with 5%.
5. **Watching errors alone caught 1 of the 5 incidents.**

## Design reasoning (not measured here)

- Choose the sample size from how many bad answers you can accept before the alert, not from a round number.
- Alert on a comparison with a healthy baseline. Fixed limits go out of date with every prompt change.

## Limits

- A real checker makes mistakes, which adds delay and false alarms.
- Alert limits were set by hand, not tuned.
- Redaction covers emails, Indian mobile numbers and card numbers only. Names and addresses pass through.
- The store writes one span at a time. Heavy traffic needs batching.

## Next

- Use the detectors from Challenge 01 as the checker and include their mistakes.
- Export spans in OpenTelemetry format.
