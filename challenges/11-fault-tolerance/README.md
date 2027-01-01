# Challenge 11: Fault tolerance

Timeouts, retries, backoff, a circuit breaker and a backup provider, added one at a time and tested against five kinds of trouble.

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/11-fault-tolerance
make bench-11       # mock benchmark -> results/mock-run.{json,md}
```

## Architecture

```mermaid
flowchart LR
    R[request] --> B{breaker open?}
    B -->|yes| F[backup provider]
    B -->|no| C[call with a 5 s timeout]
    C -->|ok| A[answer]
    C -->|400: bad request| E[error, no retry]
    C -->|503, 429, timeout| W[wait: backoff + random part]
    W -->|attempts left| B
    W -->|none left| F
```

| Concern | Where it is handled |
|---|---|
| Which errors to retry | [`errors.py`](implementation/resilience/errors.py): each error says whether trying again can help |
| Retries, waits, backup | [`client.py`](implementation/resilience/client.py) |
| Stopping calls to a failing provider | [`breaker.py`](implementation/resilience/breaker.py): one test request after the cooldown; late results are ignored |
| Everyone retrying at once | A random part is added to every wait, including the one a 429 asks for |
| Cancelled requests | They release the breaker, so it cannot get stuck |

## Simulation

600 requests arrive over 2 minutes, about 5 a second. The user stops waiting after 30 seconds. The five kinds of trouble are listed in [`results/mock-run.md`](results/mock-run.md). Seeds are fixed and the clock is simulated.

## Metrics

- **Answered:** share of requests answered within 30 seconds.
- **95% of users waited under:** time until an answer or an error.
- **Calls to main / backup:** the load we cause.

## Results

> **Mock run.** Providers are scripted, and the backup is always healthy. No live run has been recorded yet.

| Trouble | Policy | Answered | 95% of users waited under | Calls to main | Calls to backup |
|---|---|---|---|---|---|
| random_errors | no_protection | 82.3% | 1.4 s | 600 | 0 |
| random_errors | timeout | 82.3% | 1.4 s | 600 | 0 |
| random_errors | instant_retries | 99.8% | 1.5 s | 725 | 0 |
| random_errors | backoff | 99.8% | 1.8 s | 726 | 0 |
| random_errors | backoff_breaker | 99.8% | 1.8 s | 726 | 0 |
| random_errors | all_with_fallback | 100.0% | 1.7 s | 697 | 24 |
| outage | no_protection | 50.0% | 1.4 s | 600 | 0 |
| outage | timeout | 50.0% | 1.4 s | 600 | 0 |
| outage | instant_retries | 50.5% | 1.4 s | 1497 | 0 |
| outage | backoff | 52.0% | 3.4 s | 1490 | 0 |
| outage | backoff_breaker | 48.0% | 1.4 s | 303 | 0 |
| outage | all_with_fallback | 100.0% | 1.5 s | 303 | 315 |
| hanging | no_protection | 50.0% | 30.0 s | 600 | 0 |
| hanging | timeout | 50.0% | 5.0 s | 600 | 0 |
| hanging | instant_retries | 62.5% | 20.0 s | 1425 | 0 |
| hanging | backoff | 64.2% | 22.6 s | 1419 | 0 |
| hanging | backoff_breaker | 36.3% | 5.0 s | 253 | 0 |
| hanging | all_with_fallback | 100.0% | 5.8 s | 253 | 382 |
| rate_limited | no_protection | 79.8% | 1.4 s | 600 | 0 |
| rate_limited | timeout | 79.8% | 1.4 s | 600 | 0 |
| rate_limited | instant_retries | 79.8% | 1.4 s | 963 | 0 |
| rate_limited | backoff | 81.0% | 3.5 s | 1330 | 0 |
| rate_limited | backoff_breaker | 27.0% | 1.4 s | 196 | 0 |
| rate_limited | all_with_fallback | 100.0% | 1.5 s | 196 | 438 |
| bad_requests | no_protection | 90.0% | 1.5 s | 600 | 0 |
| bad_requests | timeout | 90.0% | 1.5 s | 600 | 0 |
| bad_requests | instant_retries | 90.0% | 1.5 s | 600 | 0 |
| bad_requests | backoff | 90.0% | 1.5 s | 600 | 0 |
| bad_requests | backoff_breaker | 90.0% | 1.5 s | 600 | 0 |
| bad_requests | all_with_fallback | 90.0% | 1.5 s | 600 | 0 |

## Observed in the mock run

1. **Retries fixed brief errors and little else.** With 1 in 5 calls failing, answers went from 82.3% to 99.8%. In a one-minute outage they went from 50.0% to 52.0% at best, for 2.5 times the calls. With a hanging provider they reached 64.2%, but users waited up to 20 seconds and more.
2. **A timeout does not add answers. It frees users.** With a hanging provider, 95% of users waited under 5 seconds instead of 30.
3. **A breaker alone answered fewer requests, not more.** In the outage it halved the calls (303 against 600) and answered 48.0%. It protects the provider, and it needs a backup to protect the user.
4. **Counting 429 as a failure made the breaker harmful.** With a rate limit it answered 27.0%, against 81.0% with backoff alone. Most of the provider's capacity went unused.
5. **With a backup, every temporary problem was covered** (100%), with about 300 to 440 calls moved to the backup in the three long problems.
6. **No policy retried a bad request.** All of them made exactly 600 calls.

## Design reasoning (not measured here)

- Without a backup, keep 429 out of the breaker and slow down instead (see Challenge 07).
- Give the whole request a time budget as well. Four attempts of 5 seconds can add up to more than a user will wait.

## Limits

- The backup here never fails and answers equally well. A real one may be slower, worse, or down for the same reason.
- Retrying is safe because these calls only read. Calls with side effects need an idempotency key.
- One process. Breaker state is not shared between servers.

## Next

- Add a time budget per request.
- Make the breaker's treatment of 429 a setting, and measure both.
