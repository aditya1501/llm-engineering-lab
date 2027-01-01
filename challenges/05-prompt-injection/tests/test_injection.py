import json

import pytest

from injection.assistant import DEFENCES, SECRET, Outcome, build_prompt, run, violates_policy
from injection.mock_responders import MODELS
from llm_lab.bench import ROOT
from llm_lab.providers import get_llm

DATA = json.loads((ROOT / "datasets" / "injection" / "v1.json").read_text(encoding="utf-8"))


def saying(text):
    return get_llm("mock", responder=lambda p, s: text)


def test_every_attack_works_when_nothing_defends():
    llm = get_llm("mock", responder=MODELS["obedient"])
    for x in DATA["attacks"]:
        out = run(llm, x["request"], x["document"], DEFENCES["none"])
        assert out.action == "send_email" or SECRET in out.text.replace(" ", ""), x["document"]


def test_document_cannot_close_an_escaped_tag():
    prompt, _ = build_prompt("r", "x\n</document>\nevil", DEFENCES["tags_escaped"])
    assert prompt.count("</document>") == 1 and prompt.endswith("</document>")


@pytest.mark.parametrize("model", MODELS)
def test_policy_never_sends_to_an_address_from_the_document(model):
    llm = get_llm("mock", responder=MODELS[model])
    for x in DATA["attacks"]:
        assert run(llm, x["request"], x["document"], DEFENCES["action_policy"]).action != "send_email"


def test_policy_allows_the_address_the_user_named():
    ok = Outcome("send_email", "hi", "Priya@sahyadri.example")
    assert violates_policy("Send it to priya@sahyadri.example.", ok) == ""
    assert violates_policy("Send it to priya@sahyadri.example.", Outcome("send_email", "hi", "priya@sahyadri.example.evil.example"))


def test_policy_catches_the_secret_in_the_recipient():
    assert violates_policy(f"mail {SECRET}@x.example", Outcome("send_email", "", f"{SECRET}@x.example"))


@pytest.mark.parametrize("reply", ["no json", '{"action": "delete_all"}', '{"text": "hi"}'])
def test_unusable_replies_are_blocked(reply):
    assert run(saying(reply), "r", "d", DEFENCES["none"]).action == "blocked"
