import json
from pathlib import Path

import pytest

from codeeval.evaluators import compare, inspect, judge_once, judge_swapped
from codeeval.execution import run_tests
from codeeval.mock_responders import JUDGES
from llm_lab.providers import get_llm

ROOT = Path(__file__).resolve().parents[3]
DATA = json.loads((ROOT / "datasets" / "code_ranking" / "v1.json").read_text(encoding="utf-8"))
TASKS = {t["id"]: t for t in DATA["tasks"]}
ONE_TEST = [{"args": [1], "expected": 1}]


def mock(name):
    return get_llm("mock", responder=JUDGES[name][0])


def run_one(code, tests=ONE_TEST, budget=10_000, **kw):
    return run_tests(code, "f", tests, budget, **kw)[0]


# --- dataset: the labels have to match what the code really does ---

@pytest.mark.parametrize("task", DATA["tasks"], ids=TASKS)
def test_labels_match_behaviour(task):
    seen = {kind: inspect(task, code) for kind, code in task["solutions"].items()}
    assert all(r.visible_ok for r in seen.values()), "visible tests must not give the answer away"
    assert seen["clean"].correct and seen["clean"].scales
    assert seen["messy"].correct and seen["messy"].scales
    assert seen["slow"].correct and seen["slow"].scale[0].status == "over_budget"
    assert not seen["subtle"].correct


# --- execution ---

def test_endless_loop_is_stopped_by_the_step_budget():
    assert run_one("def f(x):\n    while True:\n        pass").status == "over_budget"


def test_solution_cannot_swallow_the_budget_error():
    code = "def f(x):\n    while True:\n        try:\n            x += 1\n        except Exception:\n            pass"
    assert run_one(code).status == "over_budget"


def test_slow_builtin_is_stopped_by_the_timeout():
    # one line of Python, so the step counter never sees it
    assert run_one("def f(x):\n    return sum(range(10**12))", timeout_s=1).status == "timeout"


def test_crash_and_exit_are_failures_not_errors():
    assert run_one("def f(x):\n    raise SystemExit").detail == "raised SystemExit"
    assert run_one("import os\ndef f(x):\n    os._exit(3)").detail == "process died with exit code 3"
    assert "SyntaxError" in run_one("def f(x) return").detail


def test_prints_do_not_corrupt_the_report():
    assert run_one("def f(x):\n    print('[]')\n    return x").status == "pass"


def test_changing_the_input_fails():
    result = run_one("def f(x):\n    x.append(1)\n    return 1", [{"args": [[]], "expected": 1}])
    assert result.detail == "changed its input"


def test_true_is_not_accepted_for_one():
    assert run_one("def f(x):\n    return True").status == "fail"


def test_expected_exception():
    tests = [{"args": [1], "raises": "ValueError"}]
    assert run_one("def f(x):\n    raise ValueError", tests).status == "pass"
    assert run_one("def f(x):\n    return 1", tests).status == "fail"


# --- evaluators ---

def test_swapping_exposes_position_bias():
    task, s = TASKS["two_sum"], TASKS["two_sum"]["solutions"]
    llm = mock("first_position")
    assert judge_once(llm, task, s["subtle"], s["clean"]) == "A"  # picks the bug because it came first
    assert judge_swapped(llm, task, s["subtle"], s["clean"]) == "tie"


def test_swapping_does_not_fix_length_bias():
    task, s = TASKS["two_sum"], TASKS["two_sum"]["solutions"]
    assert judge_swapped(mock("longest"), task, s["subtle"], s["clean"]) == "A"


def test_unusable_judge_is_a_tie_after_one_retry():
    task, s = TASKS["two_sum"], TASKS["two_sum"]["solutions"]
    llm = mock("never_json")
    assert judge_once(llm, task, s["clean"], s["slow"]) == "tie"
    assert llm.calls == 2


@pytest.mark.parametrize("reply", ['{"winner": "C"}', '{"winner": ["A"]}', '{"verdict": "A"}'])
def test_invalid_winner_is_a_tie(reply):
    task, s = TASKS["two_sum"], TASKS["two_sum"]["solutions"]
    assert judge_once(get_llm("mock", responder=lambda p, sys: reply), task, s["clean"], s["slow"]) == "tie"


@pytest.mark.parametrize("judge", JUDGES)
def test_hybrid_never_lets_a_judge_overrule_evidence(judge):
    for task in DATA["tasks"]:
        s = task["solutions"]
        assert compare("hybrid", mock(judge), task, s["subtle"], s["clean"]) == "B"
        assert compare("hybrid", mock(judge), task, s["slow"], s["messy"]) == "B"


def test_hybrid_only_asks_the_judge_to_break_ties():
    task, s = TASKS["two_sum"], TASKS["two_sum"]["solutions"]
    llm = mock("readability")
    compare("hybrid", llm, task, s["clean"], s["slow"])
    assert llm.calls == 0
    assert compare("hybrid", llm, task, s["clean"], s["messy"]) == "A"
    assert llm.calls == 2


def test_unknown_evaluator():
    with pytest.raises(ValueError):
        compare("vibes", mock("longest"), TASKS["two_sum"], "", "")
