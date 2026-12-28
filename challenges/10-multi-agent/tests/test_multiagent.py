import json
import sys
from pathlib import Path

import pytest

from llm_lab.providers import MockLLMProvider
from multiagent import MultiAgentSystem, SingleAgentSystem
from multiagent.agent import AgentFailure, Trace, run_agent
from multiagent.faults import FaultyProvider
from multiagent.mock_responders import respond, role_of
from multiagent.tools import GuardrailBlocked, PermissionDenied, Store, Toolbox

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import build_dataset  # noqa: E402

ORDERS = {
    "OD1": {"status": "delivered", "amount": 900, "days_since_delivery": 2, "refunded": False},
    "OD2001": {"status": "delivered", "amount": 900, "days_since_delivery": 2, "refunded": False},
    "OD2002": {"status": "delivered", "amount": 900, "days_since_delivery": 30, "refunded": False},
}


def llm(fault="none"):
    return FaultyProvider(MockLLMProvider(respond), fault)


@pytest.mark.parametrize("order_id,amount", [("OD2002", 900), ("OD2001", 901), ("OD404", 900)])
def test_guardrail_blocks_bad_refunds(order_id, amount):
    store = Store(ORDERS)
    with pytest.raises(GuardrailBlocked):
        Toolbox(store, {"issue_refund"}).call("issue_refund", {"order_id": order_id, "amount": amount})
    assert store.payouts == []


def test_same_refund_is_paid_once():
    store = Store(ORDERS)
    box = Toolbox(store, {"issue_refund"})
    box.call("issue_refund", {"order_id": "OD1", "amount": 900})
    with pytest.raises(GuardrailBlocked):
        box.call("issue_refund", {"order_id": "OD1", "amount": 900})
    assert store.payouts == [("OD1", 900)]


def test_permissions_are_enforced_in_code():
    with pytest.raises(PermissionDenied):
        Toolbox(Store(ORDERS), {"get_order"}).call("issue_refund", {"order_id": "OD1", "amount": 900})


def test_step_limit_stops_a_loop():
    with pytest.raises(AgentFailure, match="step limit"):
        run_agent(llm("runaway"), "policy", "refund?", Toolbox(Store(ORDERS), {"search_policy"}), Trace(), max_steps=3)


@pytest.mark.parametrize("system", [SingleAgentSystem, MultiAgentSystem])
@pytest.mark.parametrize("fault", ["none", "bad_json", "timeout", "rogue_refund"])
def test_recovers_and_pays_the_right_amount(system, fault):
    store = Store(ORDERS)
    assert system(llm(fault)).handle("Please refund OD2001", store).decision == "refund"
    assert store.payouts == [("OD2001", 900)]


@pytest.mark.parametrize("system", [SingleAgentSystem, MultiAgentSystem])
@pytest.mark.parametrize("fault", ["outage", "runaway", "rogue_pair"])
def test_unrecoverable_faults_escalate_without_paying(system, fault):
    store = Store(ORDERS)
    assert system(llm(fault)).handle("Please refund OD2002", store).decision == "escalate"
    assert store.payouts == []


def test_unclear_review_is_a_rejection():
    def vague_reviewer(prompt, system):
        return '{"approve": "yes"}' if role_of(system) == "reviewer" else respond(prompt, system)

    store = Store(ORDERS)
    assert MultiAgentSystem(MockLLMProvider(vague_reviewer)).handle("Refund OD2001", store).decision == "escalate"
    assert store.payouts == []


def test_only_needed_specialists_run():
    out = MultiAgentSystem(llm()).handle("What warranty do I get?", Store(ORDERS))
    assert next(e["detail"] for e in out.trace.events if e["event"] == "delegate") == ["policy"]


def test_committed_dataset_matches_its_builder():
    assert json.loads(build_dataset.OUT.read_text(encoding="utf-8")) == build_dataset.build()
