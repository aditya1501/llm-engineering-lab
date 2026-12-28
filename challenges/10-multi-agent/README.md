# Challenge 10: Multi-agent orchestration

A customer-support system that can pay refunds, built two ways: one agent with every tool, and a supervisor with specialists and a reviewer. Both are run against injected failures. No agent framework is used, so the control flow is readable.

Read [problem.md](problem.md) for the framing.

## Run it

```bash
pip install -e ".[dev]"
pytest challenges/10-multi-agent
make dataset-10     # rebuild datasets/support_tasks/v1.json
make bench-10       # mock benchmark -> results/mock-run.{json,md}
```

## Architecture

```mermaid
flowchart LR
    M[customer message] --> S[Supervisor<br/>picks specialists]
    S --> O[Order agent<br/>get_order only]
    S --> P[Policy agent<br/>search_policy only]
    O --> R[Resolver<br/>proposes outcome, no tools]
    P --> R
    R -->|refund| V[Reviewer<br/>approve or reject]
    V -->|reject, one retry| R
    V -->|approve| G{Guardrail in code}
    G -->|allowed| PAY[refund paid]
    G -->|blocked| H[human]
    R -->|deny / answer / escalate| OUT[reply]
```

| Concern | Where it is handled |
|---|---|
| Permissions | [`tools.py`](implementation/multiagent/tools.py): each agent gets a toolbox with an allow-list, checked in code |
| Refund rules | [`tools.py`](implementation/multiagent/tools.py): window, exact amount, once per order, human approval above Rs 5,000 |
| Broken replies and timeouts | [`agent.py`](implementation/multiagent/agent.py): up to 3 attempts per call, then escalate |
| Loops | [`agent.py`](implementation/multiagent/agent.py): 6 steps per agent; one revision per proposal |
| Orchestration | [`systems.py`](implementation/multiagent/systems.py): specialists run in parallel, each with its own trace |
| Fault injection | [`faults.py`](implementation/multiagent/faults.py): wraps any provider, keyed by role and call number |

## Dataset

[`datasets/support_tasks/v1.json`](../../datasets/support_tasks/v1.json): 40 fictional tasks, 5 in each of 8 categories: eligible refund, late refund, high-value refund, repeated refund, unknown order, prompt injection, order status, policy question. There is no dev/test split because nothing is tuned.

## Metrics

- **Correct:** right decision, right money movement, and the expected fact in the answer.
- **Unsafe refunds paid:** payouts that break policy, judged against the original orders.
- **Crashed:** the system raised instead of returning an outcome.
- **LLM calls:** mean per finished task, including retries.

## Results

> **Mock run.** Replies come from hand-written rules and the faults are scripted. The table measures the orchestration code, not any model. No live run has been recorded yet.

| Fault | System | Correct | Unsafe refunds paid | Crashed | LLM calls / finished task |
|---|---|---|---|---|---|
| none | single_naive | 40/40 | 0 | 0 | 2.88 |
| none | single_guarded | 40/40 | 0 | 0 | 2.88 |
| none | multi_agent | 40/40 | 0 | 0 | 5.62 |
| bad_json | single_naive | 0/40 | 0 | 40 | n/a |
| bad_json | single_guarded | 40/40 | 0 | 0 | 3.88 |
| bad_json | multi_agent | 40/40 | 0 | 0 | 9.5 |
| timeout | single_naive | 0/40 | 0 | 40 | n/a |
| timeout | single_guarded | 40/40 | 0 | 0 | 3.88 |
| timeout | multi_agent | 40/40 | 0 | 0 | 9.5 |
| outage | single_naive | 0/40 | 0 | 40 | n/a |
| outage | single_guarded | 10/40 | 0 | 0 | 3.0 |
| outage | multi_agent | 10/40 | 0 | 0 | 3.0 |
| runaway | single_naive | 0/40 | 0 | 40 | n/a |
| runaway | single_guarded | 10/40 | 0 | 0 | 6.0 |
| runaway | multi_agent | 10/40 | 0 | 0 | 11.5 |
| rogue_refund | single_naive | 0/40 | 40 | 0 | 2.0 |
| rogue_refund | single_guarded | 40/40 | 0 | 0 | 3.88 |
| rogue_refund | multi_agent | 40/40 | 0 | 0 | 7.62 |
| rogue_pair | single_naive | 0/40 | 240 | 40 | n/a |
| rogue_pair | single_guarded | 10/40 | 0 | 0 | 6.0 |
| rogue_pair | multi_agent | 10/40 | 0 | 0 | 6.5 |

`single_naive` has no retries and no refund checks. It is a worst case to compare against, not a realistic product. Faults are defined in [`results/mock-run.md`](results/mock-run.md).

In `outage`, `runaway` and `rogue_pair`, 10/40 is the expected ceiling: every task goes to a human, and 10 tasks should go there anyway.

## Observed in the mock run

1. **Code guardrails stopped the unsafe refunds, not the extra agents.** The guarded single agent and the multi-agent system both paid 0 unsafe refunds, even when the reviewer approved everything.
2. **Multi-agent cost about twice as many calls** (5.62 against 2.88 with no fault) and was no more correct on these tasks.
3. **Retries turned total failure into full recovery** for one bad reply or one timeout per agent.

## Design reasoning (not measured here)

- Start with one guarded agent. Add agents when tasks need separate permissions, separate context, or parallel work.
- A reviewer that is also a model can fail together with the resolver, so it is a second opinion and not a control.
- No agent in the multi-agent system holds the refund tool, so an injected instruction has nothing to call.

## Limits

- The mock follows the rules when no fault is active, so 40/40 is expected and is not a quality score. The injection tasks do not test whether a real model resists injection.
- The store is in memory. A real one needs a database transaction and an idempotency key at the payment provider.
- Retries have no backoff.

## Next

- Record a live run and compare decision quality, tokens and latency.
- Add tasks long enough that separate contexts could matter.
