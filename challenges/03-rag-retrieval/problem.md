# Problem: does hybrid search or re-ranking find better passages?

A support bot can only answer from the passages it is given. If search returns the wrong one, the model answers confidently from the wrong text. Teams often add hybrid search and a re-ranker because others do. This challenge checks what each step adds, and for which kind of question.

**Success looks like**

1. The right passage is in the top 3, because that is what the model reads.
2. The result is broken down by question type, so a gain in one type cannot hide a loss in another.
3. Each added step has to earn its place.
