# Problem: which protection helps with which failure?

Model providers return errors, slow down, hang and refuse traffic. Retries are the usual answer. They fix brief errors, but during an outage they multiply the load and make users wait longer for the same failure.

**Success looks like**

1. Users get an answer, or a quick and honest error.
2. A struggling provider gets less traffic from us, not more.
3. A request that can never succeed is sent once.
