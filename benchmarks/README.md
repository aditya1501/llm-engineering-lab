# Benchmarks

Index of benchmark results across challenges. Each challenge owns its results in `challenges/NN-*/results/`. This page only links to them.

| Challenge | Run | Mode | Provider / model | Results |
|---|---|---|---|---|
| 01 Hallucination detection | `mock-run` | mock | heuristic responders + hashing embedder | [results/mock-run.md](../challenges/01-hallucination-detection/results/mock-run.md) |
| 02 LLM response evaluation | `mock-run` | mock | scripted judges with known weaknesses | [results/mock-run.md](../challenges/02-llm-evaluation/results/mock-run.md) |
| 03 RAG retrieval | `mock-run` | mock | hashing embedder | [results/mock-run.md](../challenges/03-rag-retrieval/results/mock-run.md) |
| 04 Chunking strategies | `mock-run` | mock | BM25 + hashing embedder | [results/mock-run.md](../challenges/04-chunking-strategies/results/mock-run.md) |
| 05 Prompt injection defense | `mock-run` | mock | scripted models that fall for attacks | [results/mock-run.md](../challenges/05-prompt-injection/results/mock-run.md) |
| 06 Semantic caching | `mock-run` | mock | hashing embedder | [results/mock-run.md](../challenges/06-semantic-caching/results/mock-run.md) |
| 07 Rate limiting | `mock-run` | mock | simulated traffic | [results/mock-run.md](../challenges/07-rate-limiting/results/mock-run.md) |
| 08 Cost optimization | `mock-run` | mock | scripted models, made-up prices | [results/mock-run.md](../challenges/08-cost-optimization/results/mock-run.md) |
| 09 Streaming | `mock-run` | mock | scripted model and readers, simulated clock | [results/mock-run.md](../challenges/09-streaming/results/mock-run.md) |
| 10 Multi-agent orchestration | `mock-run` | mock | rule-based responder + injected faults | [results/mock-run.md](../challenges/10-multi-agent/results/mock-run.md) |
| 11 Fault tolerance | `mock-run` | mock | scripted providers, simulated clock | [results/mock-run.md](../challenges/11-fault-tolerance/results/mock-run.md) |
| 12 Observability | `mock-run` | mock | simulated traffic and incidents | [results/mock-run.md](../challenges/12-observability/results/mock-run.md) |

No live runs have been recorded yet. To add one, run a challenge's benchmark with `--provider openai|anthropic`, commit the generated files, and add a row here.
