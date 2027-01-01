# Challenge 07: Rate limiting

Four limiter algorithms under three kinds of traffic, then four ways to limit tokens when the length of the answer is not known in advance.

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/07-rate-limiting
make bench-07       # mock benchmark -> results/mock-run.{json,md}
```

The Redis tests, including 400 parallel calls from 20 threads, need a server: `make services`, then `REDIS_URL=redis://localhost:6379/0 pytest challenges/07-rate-limiting`.

## Architecture

```mermaid
flowchart LR
    R[request] --> E[reserve prompt + largest possible answer]
    E --> B{enough in the bucket?}
    B -->|no| W[refuse, say how long to wait]
    B -->|yes| M[model call]
    M --> S[settle: give back what was not used]
    S --> B
```

| Concern | Where it is handled |
|---|---|
| Algorithms | [`limiters.py`](implementation/ratelimit/limiters.py) |
| Unknown answer length | `TokenBucket.settle` corrects the reservation afterwards, and can go into debt |
| Many servers | [`redis_bucket.py`](implementation/ratelimit/redis_bucket.py): a Lua script that Redis runs as one step, on the Redis clock |
| A clock that goes backwards | The bucket ignores it |

## Simulation

Three request patterns against a limit of 60 per minute: `steady` (below the limit), `edge_burst` (60 just before a minute ends and 60 just after), and `overload` (three times the limit). Then 200 requests with short and long prompts against 60,000 tokens per minute. Seeds are fixed and the clock is simulated.

## Metrics

- **Busiest 60 s:** the most that was accepted in any 60-second span.
- **Over the limit by:** how far that is above the limit.

## Results

> **Mock run.** Traffic is simulated. Redis is covered by tests, not by this table. No live run has been recorded yet.

| Limit | Traffic | Limiter | Accepted | Busiest 60 s | Over the limit by |
|---|---|---|---|---|---|
| 60 requests/min | steady | fixed_window | 240/240 | 48 | 0% |
| 60 requests/min | steady | sliding_log | 240/240 | 48 | 0% |
| 60 requests/min | steady | sliding_counter | 240/240 | 48 | 0% |
| 60 requests/min | steady | token_bucket | 240/240 | 48 | 0% |
| 60 requests/min | steady | token_bucket_burst_10 | 240/240 | 48 | 0% |
| 60 requests/min | edge_burst | fixed_window | 120/120 | 120 | 100% |
| 60 requests/min | edge_burst | sliding_log | 60/120 | 60 | 0% |
| 60 requests/min | edge_burst | sliding_counter | 62/120 | 62 | 3% |
| 60 requests/min | edge_burst | token_bucket | 67/120 | 67 | 12% |
| 60 requests/min | edge_burst | token_bucket_burst_10 | 17/120 | 17 | 0% |
| 60 requests/min | overload | fixed_window | 300/900 | 81 | 35% |
| 60 requests/min | overload | sliding_log | 300/900 | 60 | 0% |
| 60 requests/min | overload | sliding_counter | 296/900 | 61 | 2% |
| 60 requests/min | overload | token_bucket | 359/900 | 119 | 98% |
| 60 requests/min | overload | token_bucket_burst_10 | 309/900 | 69 | 15% |
| 60,000 tokens/min | mixed_prompts | count_requests | 200/200 | 103461 | 72% |
| 60,000 tokens/min | mixed_prompts | count_input | 185/200 | 77137 | 29% |
| 60,000 tokens/min | mixed_prompts | reserve_max_output | 168/200 | 50827 | 0% |
| 60,000 tokens/min | mixed_prompts | reserve_and_settle | 176/200 | 62727 | 5% |

## Observed in the mock run

1. **A fixed window let through twice the limit** in `edge_burst`: 120 requests within a few seconds.
2. **A token bucket is not a strict cap.** With a full-size burst it reached 119 in 60 seconds under overload, because it can spend a full bucket and the refill. A burst of 10 brought that down to 69.
3. **The sliding counter was nearly exact** (at most 3% over) with two numbers per user. The sliding log was exact, but stores every request.
4. **Counting requests did not protect a token limit.** It went 72% over. Counting only the prompt went 29% over.
5. **Settling afterwards recovered capacity.** It accepted 176 requests against 168 with reservations alone, and went 5% over because of its burst.

## Design reasoning (not measured here)

- Use a token bucket when short bursts are fine, and a sliding counter when the provider's limit is strict.
- Set the bucket's rate below the provider's limit to leave room for the burst.

## Limits

- Simulated traffic, one user at a time.
- `settle` exists only in the in-memory bucket.
- The Redis bucket needs Redis to be up. Decide beforehand whether to allow or refuse traffic when it is not.

## Next

- Add `settle` to the Redis script.
- Limit per user and per organisation at the same time.
