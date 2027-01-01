import json

import pytest

from costopt import mock_responders
from costopt.pipeline import PRICE, Pipeline, Plan
from llm_lab.bench import ROOT
from llm_lab.providers import get_llm

DATA = json.loads((ROOT / "datasets" / "shop_questions" / "v1.json").read_text(encoding="utf-8"))
FACTS = ["The steel bottle costs Rs 300.", "The jute bag costs Rs 200.", "The clay pot costs Rs 50."]


def pipe(**plan):
    return Pipeline({m: get_llm("mock", responder=getattr(mock_responders, m)) for m in ("small", "large")}, Plan(**plan))


def test_large_model_matches_every_gold_answer():
    p = pipe()
    assert all(p.answer(DATA["facts"], q["text"]) == q["answer"] for q in DATA["questions"])


def test_rules_send_sums_to_the_large_model():
    p = pipe(route="rules")
    assert p.answer(FACTS, "What do the [steel bottle] and the [jute bag] cost together?") == "500"
    assert p.answer(FACTS, "What does the [jute bag] cost?") == "200"
    assert p.calls == {"small": 1, "large": 1}


def test_cascade_escalates_only_when_the_small_model_says_so():
    p = pipe(route="cascade")
    assert p.answer(FACTS, "Which is the cheapest: [steel bottle], [jute bag], [clay pot]?") == "clay pot"
    assert p.calls == {"small": 1, "large": 1}
    assert p.answer(FACTS, "What do the [steel bottle] and the [jute bag] cost together?") == "300"  # wrong, and unnoticed
    assert p.calls == {"small": 2, "large": 1}


def test_cost_adds_input_and_output_of_both_calls():
    p = pipe(route="cascade")
    p.answer(FACTS, "Which is the cheapest: [steel bottle], [jute bag], [clay pot]?")
    s, large = p.models["small"], p.models["large"]
    assert p.cost == (s.input_tokens * PRICE["small"]["in"] + s.output_tokens * PRICE["small"]["out"]
                      + large.input_tokens * PRICE["large"]["in"] + large.output_tokens * PRICE["large"]["out"])


def test_cache_is_not_used_after_a_price_changes():
    p = pipe(cache=True)
    q = "What does the [jute bag] cost?"
    assert p.answer(FACTS, q) == p.answer(FACTS, q) == "200"
    assert p.calls["large"] == 1
    assert p.answer(["The jute bag costs Rs 250."], q) == "250"


@pytest.mark.parametrize("question, kept", [("What does the [jute bag] cost?", 1), ("zzz", 3)])
def test_shortening_keeps_matches_or_everything(question, kept):
    assert len(pipe(keep_facts=1)._shorten(FACTS, question)) == kept
