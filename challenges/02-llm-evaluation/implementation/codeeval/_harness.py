"""Runs inside a child process: load one solution, run its tests, print JSON.

Cost is measured in executed lines, not seconds, so "too slow" means the same
thing on a laptop and in CI.
"""

import contextlib
import copy
import io
import json
import sys


class BudgetExceeded(BaseException):
    """BaseException, so a solution's own `except Exception` cannot swallow it."""


def call_with_budget(fn, args, budget):
    steps = 0

    def tracer(frame, event, arg):
        nonlocal steps
        steps += 1
        if steps > budget:
            raise BudgetExceeded
        return tracer

    sys.settrace(tracer)
    try:
        return fn(*args)
    finally:
        sys.settrace(None)


def run_test(fn, test, budget):
    args = eval(test["args_expr"]) if "args_expr" in test else test["args"]
    want = eval(test["expected_expr"]) if "expected_expr" in test else test.get("expected")
    before = copy.deepcopy(args)
    try:
        got = call_with_budget(fn, args, budget)
    except BudgetExceeded:
        return "over_budget", f"more than {budget} steps"
    except BaseException as e:  # a solution may raise anything, including SystemExit
        name = type(e).__name__
        return ("pass", "") if test.get("raises") == name else ("fail", f"raised {name}")
    if "raises" in test:
        return "fail", f"expected {test['raises']}, got {got!r:.80}"
    if args != before:
        return "fail", "changed its input"
    # bool is an int in Python, so compare types too: True must not pass for 1
    if type(got) is not type(want) or got != want:
        return "fail", f"got {got!r:.80}, want {want!r:.80}"
    return "pass", ""


def main():
    job = json.load(sys.stdin)
    out = []
    with contextlib.redirect_stdout(io.StringIO()):  # prints must not corrupt the JSON report
        namespace = {"__name__": "solution"}
        try:
            exec(compile(job["code"], "solution.py", "exec"), namespace)
            fn = namespace[job["function"]]
        except BaseException as e:
            out = [{"status": "fail", "detail": f"did not load: {type(e).__name__}"} for _ in job["tests"]]
        else:
            for test in job["tests"]:
                status, detail = run_test(fn, test, job["budget"])
                out.append({"status": status, "detail": detail})
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main()
