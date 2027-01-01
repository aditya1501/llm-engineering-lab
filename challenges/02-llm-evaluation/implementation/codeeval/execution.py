"""Run a solution against tests in a separate process, with time and memory limits.

This protects the benchmark from crashes and endless loops. It is not a security
sandbox: run code you do not trust inside a container without network access.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HARNESS = Path(__file__).with_name("_harness.py")
MEMORY_BYTES = 1024**3


@dataclass(frozen=True)
class TestResult:
    __test__ = False  # not a pytest class
    status: str  # pass | fail | over_budget | timeout
    detail: str = ""


def _limit_memory() -> None:
    import resource

    try:
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    except (ValueError, OSError):
        pass  # macOS does not support this limit


def run_tests(code: str, function: str, tests: list[dict], budget: int, timeout_s: float = 20.0) -> list[TestResult]:
    job = json.dumps({"code": code, "function": function, "tests": tests, "budget": budget})
    with tempfile.TemporaryDirectory() as cwd:
        try:
            done = subprocess.run(
                [sys.executable, "-I", str(HARNESS)], input=job, capture_output=True, text=True, timeout=timeout_s,
                cwd=cwd, env={}, preexec_fn=_limit_memory if sys.platform != "win32" else None,
            )
        except subprocess.TimeoutExpired:
            return [TestResult("timeout", f"no result after {timeout_s}s")] * len(tests)
    try:
        rows = json.loads(done.stdout)
    except json.JSONDecodeError:
        return [TestResult("fail", f"process died with exit code {done.returncode}")] * len(tests)
    return [TestResult(**r) for r in rows]
