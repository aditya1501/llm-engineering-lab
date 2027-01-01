# Problem: which ranking of AI-written code can you trust?

Teams compare AI-written solutions all the time: to choose a model, to check a prompt change, or to collect preference data. The usual shortcut is to run a few example tests or to ask another model which answer is better.

Both can fail quietly. Example tests miss edge cases. A model judge can prefer the first answer, or the longer one, and still sound confident. This challenge asks which ranking method survives those failures.

**Success looks like**

1. Buggy code is never ranked above correct code.
2. The verdict does not change when the two solutions swap places.
3. When a method cannot decide, it says "tie" instead of guessing.
