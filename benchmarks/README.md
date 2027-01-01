# Benchmarks

Index of benchmark results across challenges. Each challenge owns its results in `challenges/NN-*/results/`. This page only links to them.

| Challenge | Run | Mode | Provider / model | Results |
|---|---|---|---|---|
| 01 Hallucination detection | `mock-run` | mock | heuristic responders + hashing embedder | [results/mock-run.md](../challenges/01-hallucination-detection/results/mock-run.md) |
| 02 LLM response evaluation | `mock-run` | mock | scripted judges with known weaknesses | [results/mock-run.md](../challenges/02-llm-evaluation/results/mock-run.md) |
| 10 Multi-agent orchestration | `mock-run` | mock | rule-based responder + injected faults | [results/mock-run.md](../challenges/10-multi-agent/results/mock-run.md) |

No live runs have been recorded yet. To add one, run a challenge's benchmark with `--provider openai|anthropic`, commit the generated files, and add a row here.
