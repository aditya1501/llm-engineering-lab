"""Build datasets/shop_questions/v1.json: 90 price questions over 20 facts, generated with a fixed seed.

Item names are in [brackets] so the scripted models can find them. Real models ignore the brackets.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "datasets" / "shop_questions" / "v1.json"
ITEMS = ["steel bottle", "cotton kurta", "table lamp", "brass diya", "jute bag", "tea kettle", "wall clock", "yoga mat", "desk fan",
         "pepper mill", "silk scarf", "clay pot", "phone stand", "cricket bat", "rain coat", "spice box", "wooden stool", "photo frame",
         "lunch box", "door mat"]


def main() -> None:
    rng = random.Random(3)
    prices = dict(zip(ITEMS, rng.sample(range(100, 2000, 10), len(ITEMS))))
    questions = []

    def ask(kind: str, text: str, answer) -> None:
        questions.append({"kind": kind, "text": text, "answer": str(answer)})

    for item in rng.sample(ITEMS, 20):
        ask("one_item", f"What does the [{item}] cost?", prices[item])
    for _ in range(20):
        a, b = rng.sample(ITEMS, 2)
        if rng.random() < 0.5:
            ask("two_items", f"What do the [{a}] and the [{b}] cost together?", prices[a] + prices[b])
        else:
            ask("two_items", f"What is the difference in price between the [{a}] and the [{b}]?", abs(prices[a] - prices[b]))
    for _ in range(10):  # needs a sum, but no word in the question says so
        a, b = rng.sample(ITEMS, 2)
        budget = prices[a] + prices[b] + rng.choice([-50, 50])
        ask("hidden_sum", f"Is Rs {budget} enough for the [{a}] and the [{b}]?", "yes" if budget >= prices[a] + prices[b] else "no")
    for _ in range(10):
        trio = rng.sample(ITEMS, 3)
        ask("three_items", "Which is the cheapest: " + ", ".join(f"[{i}]" for i in trio) + "?", min(trio, key=prices.get))
    questions += [dict(q, kind="repeat") for q in rng.sample(questions, 30)]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    data = {"version": "v1", "facts": [f"The {i} costs Rs {p}." for i, p in prices.items()], "questions": questions}
    OUT.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
