"""Rank your own solution files for one of the dataset tasks, with the evidence for each position.

python rank_solutions.py two_sum my_first.py my_second.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from codeeval.evaluators import inspect

DATASET = Path(__file__).resolve().parents[3] / "datasets" / "code_ranking" / "v1.json"


def main() -> None:
    tasks = {t["id"]: t for t in json.loads(DATASET.read_text(encoding="utf-8"))["tasks"]}
    p = argparse.ArgumentParser()
    p.add_argument("task", choices=sorted(tasks))
    p.add_argument("files", nargs="+", type=Path)
    a = p.parse_args()
    task = tasks[a.task]
    reports = [(f, inspect(task, f.read_text(encoding="utf-8"))) for f in a.files]
    print(task["prompt"])
    keys = sorted({r.key for _, r in reports}, reverse=True)
    for f, r in sorted(reports, key=lambda x: x[1].key, reverse=True):
        print(f"{keys.index(r.key) + 1}. {f.name}: {r.explain()}")


if __name__ == "__main__":
    main()
