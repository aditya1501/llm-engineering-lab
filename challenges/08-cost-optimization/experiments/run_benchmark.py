"""Run every plan over the same questions: python run_benchmark.py"""

from __future__ import annotations

import json

from costopt import mock_responders
from costopt.pipeline import PLANS, Pipeline
from llm_lab import bench
from llm_lab.providers import get_llm

DATASET = bench.ROOT / "datasets" / "shop_questions" / "v1.json"


def run(a) -> list[dict]:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    baseline = None
    rows = []
    for name, plan in PLANS.items():
        pipe = Pipeline({m: get_llm("mock", responder=getattr(mock_responders, m)) for m in ("small", "large")}, plan)
        wrong = unsure = 0
        for q in data["questions"]:
            text = pipe.answer(data["facts"], q["text"])
            unsure += text == "UNSURE"
            wrong += text not in (q["answer"], "UNSURE")
        baseline = baseline or pipe.cost
        n = len(data["questions"])
        rows.append({"Plan": name, "Correct": f"{n - wrong - unsure}/{n}", "Confidently wrong": wrong, "Unsure": unsure,
                     "Cost vs always_large": f"{bench.pct(pipe.cost, baseline)}%", "Large calls": pipe.calls["large"],
                     "Small calls": pipe.calls["small"]})
    return rows


if __name__ == "__main__":
    bench.main(__file__, "Challenge 08", "Both models are scripted and the prices are made up (large costs 10 times small). This measures how "
               "the cost savers interact with known model weaknesses, not real prices or quality.", run)
