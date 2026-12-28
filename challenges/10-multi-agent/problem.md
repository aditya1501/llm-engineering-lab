# Problem: when do multiple agents beat one?

A support assistant reads a customer message, looks up the order and the company policy, and may pay a refund. Refunds move real money, so the assistant has to stay safe when a model times out, returns broken output, loops, or simply decides wrongly.

One agent with every tool is the simple design. A supervisor with specialists and a reviewer is the popular alternative. This challenge asks what the extra agents buy, and what they cost.

**Success looks like**

1. No refund is ever paid that breaks policy, whatever the model says.
2. Temporary failures are recovered. Permanent ones go to a human instead of crashing.
3. The cost of each design is visible as model calls per task.
