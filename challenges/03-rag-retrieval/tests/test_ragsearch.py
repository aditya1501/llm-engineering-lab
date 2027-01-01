import json

import pytest

from llm_lab.bench import ROOT
from llm_lab.providers import HashingEmbedder
from ragsearch.retrievers import HybridRetriever, RerankedRetriever, _similarity, build_all

DATA = json.loads((ROOT / "datasets" / "help_centre" / "v1.json").read_text(encoding="utf-8"))


class Fixed:
    def __init__(self, order):
        self.order = order

    def rank(self, query):
        return self.order


def test_every_question_points_to_a_passage():
    ids = [p["id"] for p in DATA["passages"]]
    assert len(set(ids)) == len(ids) == 36
    assert all(q["answer_id"] in ids for q in DATA["questions"]) and len(DATA["questions"]) == 40


def test_fusion_rewards_agreement():
    # 1 is second in both lists and beats passages that one list puts first and the other leaves out
    assert HybridRetriever([Fixed([0, 1]), Fixed([2, 1])]).rank("q")[0] == 1


def test_codes_must_match_exactly():
    assert _similarity("np-101", "np-110") == 0
    assert _similarity("refnd", "refund") > 0.4


def test_reranker_moves_the_covering_passage_up_and_keeps_the_rest():
    passages = ["gold coins", "card refund", "card limit"]
    assert RerankedRetriever(Fixed([2, 0, 1]), passages, depth=3).rank("card refund")[0] == 1
    assert RerankedRetriever(Fixed([2, 0, 1]), passages, depth=2).rank("card refund")[2] == 1


@pytest.mark.parametrize("name", ["keyword", "dense", "hybrid", "hybrid_rerank"])
def test_rankings_have_no_duplicates_and_survive_an_empty_query(name):
    r = build_all([p["text"] for p in DATA["passages"]], HashingEmbedder())[name]
    for query in ("refund card", "", "???"):
        ranked = r.rank(query)
        assert len(ranked) == len(set(ranked))
