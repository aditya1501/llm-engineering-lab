# Problem: how do you limit traffic when requests differ 20-fold in cost?

LLM providers limit requests and tokens per minute. A limiter that counts requests treats a 300-token question and a 6,000-token document as equal. And the cost of a request is only known after the model has answered.

**Success looks like**

1. The limit holds in *any* 60 seconds, not only from one clock minute to the next.
2. Token use stays near the limit without refusing work that would have fitted.
3. Many servers can share one limit without a race.
