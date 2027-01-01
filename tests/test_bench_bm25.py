import json
import sys

import pytest

from llm_lab import bench
from llm_lab.bm25 import BM25


def test_bm25_prefers_rare_terms_and_skips_non_matches():
    index = BM25(["card refund", "card limit", "card block", "gold"])
    assert index.rank("card refund")[0] == 0
    assert 3 not in index.rank("card refund")
    assert index.rank("nothing matches") == []
    assert BM25([]).rank("x") == []


def test_bm25_keeps_error_codes_whole():
    assert BM25(["error np-101", "error np-110"]).rank("NP-110")[0] == 1


def test_results_files_come_from_the_same_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path)])
    bench.main(__file__, "T", "note", lambda a: [{"System": "s", "Score": None}])
    assert json.loads((tmp_path / "mock-run.json").read_text())["results"] == [{"System": "s", "Score": None}]
    assert "| s | n/a |" in (tmp_path / "mock-run.md").read_text()


def test_live_run_cannot_overwrite_mock_results(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path), "--provider", "openai"])
    with pytest.raises(SystemExit):
        bench.main(__file__, "T", "n", lambda a: [{}], live_flags={"provider": ("mock", ["mock", "openai"])})
