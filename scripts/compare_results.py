"""Fail if two benchmark result files disagree on any metric.

CI uses this to prove the committed mock-run numbers are exactly what the code
produces today. If you change a detector, re-run the benchmark and commit the
new results in the same PR. Floats may differ by rounding noise between platforms.
"""

import json
import math
import sys

IGNORED = {"run", "latency_ms_mean"}


def strip(obj):
    if isinstance(obj, dict):
        return {k: strip(v) for k, v in obj.items() if k not in IGNORED}
    return obj


def same(a, b) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=1e-9) or (math.isnan(a) and math.isnan(b))
    return a == b


def main(a: str, b: str) -> int:
    ra, rb = strip(json.load(open(a, encoding="utf-8"))), strip(json.load(open(b, encoding="utf-8")))
    if not same(ra, rb):
        print("Benchmark results differ from the committed file. Re-run the benchmark and commit results/.")
        return 1
    print("Benchmark results match the committed file.")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
