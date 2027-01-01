# Challenge 09: Streaming

Pass tokens from a model to a browser, and stop paying for tokens nobody will read.

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/09-streaming
make bench-09       # mock benchmark -> results/mock-run.{json,md}
```

Try the endpoint:

```bash
pip install -e ".[api]" && make api-09
curl -N 'localhost:8000/stream?tokens=50'
```

## Architecture

```mermaid
flowchart LR
    M[model] -->|tokens| P[pump task]
    P -->|waits when full| Q[(queue, 16 tokens)]
    Q --> R[relay<br/>10 s idle timeout]
    R -->|SSE: token, done, error| B[browser]
    B -. disconnects .-> R
    R -. cancels .-> P
    P -. closes .-> M
```

| Concern | Where it is handled |
|---|---|
| Slow reader, limited memory | [`relay.py`](implementation/streaming/relay.py): a full queue pauses the model |
| Reader leaves | [`relay.py`](implementation/streaming/relay.py): the `finally` block cancels the pump and closes the model stream |
| Model hangs or fails | Idle timeout and a final `error` event without internal details |
| HTTP | [`api.py`](implementation/streaming/api.py): FastAPI with Server-Sent Events |
| Tests without waiting | [`virtual_time.py`](../../shared/llm_lab/virtual_time.py): a simulated asyncio clock, shared with Challenge 11 |

## Simulation

A scripted model sends one token every 20 ms. Five situations: a fast reader, a slow reader (100 ms a token), a reader who leaves after 20 of 1,000 tokens, a model that fails at token 50, and a model that hangs at token 50. The simulated user gives up after 60 silent seconds.

## Metrics

- **Wasted:** tokens the model produced and the reader never received.
- **Largest buffer:** most tokens waiting in memory for one reader.
- **How it ended for the client:** what the browser can tell the user.

## Results

> **Mock run.** The model and the readers are scripted and time is simulated. No live run has been recorded yet.

| Scenario | Relay | Tokens produced | Tokens received | Wasted | Largest buffer | How it ended for the client | Seconds until it ended |
|---|---|---|---|---|---|---|---|
| fast_client | naive | 200 | 200 | 0 | 1 | ended without a status | 4.0 |
| fast_client | guarded | 200 | 200 | 0 | 1 | done | 4.0 |
| slow_client | naive | 200 | 200 | 0 | 160 | ended without a status | 20.0 |
| slow_client | guarded | 200 | 200 | 0 | 16 | done | 20.0 |
| client_leaves | naive | 1000 | 20 | 980 | 980 | client left | 0.4 |
| client_leaves | guarded | 20 | 20 | 0 | 1 | client left | 0.4 |
| model_fails | naive | 50 | 50 | 0 | 1 | ended without a status | 1.0 |
| model_fails | guarded | 50 | 50 | 0 | 1 | error | 1.0 |
| model_stalls | naive | 50 | 50 | 0 | 1 | user gave up waiting | 61.0 |
| model_stalls | guarded | 50 | 50 | 0 | 1 | error | 11.0 |

## Observed in the mock run

1. **The naive relay paid for 980 tokens nobody read** after the reader left. The guarded relay stopped at 20.
2. **The buffer stayed at 16 instead of 160** with a slow reader, and the answer took the same 20 seconds.
3. **The naive relay cannot tell success from failure.** A complete answer and a broken one both just end.
4. **A hanging model was reported after 11 seconds** instead of leaving the user to give up at 61.

## Design reasoning (not measured here)

- Check that your provider stops billing when the connection closes. Not all of them promise it.
- Pausing the model only works if the provider slows down when you stop reading. Otherwise the tokens wait in network buffers.

## Limits

- No real network or provider.
- The benchmark measures the relay. The HTTP endpoint and its disconnect handling are covered by tests.
- Streams cannot resume after a dropped connection.

## Next

- Add event IDs, so a browser can resume.
- Record a live run and compare billed tokens with delivered ones.
