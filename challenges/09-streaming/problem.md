# Problem: what happens when the reader is slow, or gone?

Streaming makes answers feel fast. It also connects two sides that run at different speeds and fail separately. If the user closes the tab and the server keeps reading from the model, you pay for the rest of the answer. If the model hangs, the user stares at half a sentence.

**Success looks like**

1. The model stops when the user leaves.
2. Memory per connection has a limit, however slow the user is.
3. The browser always learns how the stream ended: done or error.
