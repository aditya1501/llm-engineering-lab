# Problem: what does splitting a document destroy?

Documents are cut into chunks before they are indexed. A cut in the wrong place separates a rule from its exception, or a number from the heading that says what it applies to. The chunk still looks fine, so nobody notices until an answer is wrong.

**Success looks like**

1. The full evidence for an answer sits inside one retrieved chunk.
2. Strategies are compared with the same context budget, so large chunks do not win by being large.
3. The storage cost of each strategy is visible.
