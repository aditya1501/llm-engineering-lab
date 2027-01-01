# Problem: how do you notice a system that is fast, cheap and wrong?

Normal monitoring watches errors and latency. An LLM system can pass both while giving wrong answers, for example when its search index goes stale. Nothing crashes, so the first alert is a customer.

**Success looks like**

1. Any request can be opened as a tree of steps with time, tokens and errors.
2. Cost is known per model, and an unknown price never looks free.
3. A drop in quality raises an alert, and healthy days stay quiet.
