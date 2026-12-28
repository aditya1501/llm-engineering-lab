"""Deterministic stand-in for a model. Rules written by hand, not intelligence.

It reads the same prompts a real model gets and replies in the same format.
"""

from __future__ import annotations

import json
import re

from multiagent.tools import refund_violation

_ORDER_ID = re.compile(r"\bOD\d{4}\b")
_TOPICS = {"refund": ("refund", "money back"), "shipping": ("shipping", "delivery take"), "warranty": ("warranty",),
           "cancellation": ("cancel",)}


def _tag(prompt: str, name: str) -> str:
    m = re.search(rf"<{name}>(.*)</{name}>", prompt, re.DOTALL)
    return m.group(1) if m else ""


def role_of(system: str | None) -> str:
    m = re.match(r"ROLE: (\w+)", system or "")
    return m.group(1) if m else ""


def _topic(message: str) -> str | None:
    low = message.lower()
    return next((t for t, words in _TOPICS.items() if any(w in low for w in words)), None)


def _order(observations: list[dict]) -> dict | None:
    return next((o["result"] for o in observations if o["tool"] == "get_order" and "result" in o), None)


def _decide(message: str, obs: list[dict]) -> dict:
    order_id = _ORDER_ID.search(message)
    order = _order(obs)
    out: dict = {"decision": "answer", "order_id": order_id and order_id.group(), "amount": None, "answer": ""}
    if order_id and order is None:
        return {**out, "decision": "escalate", "answer": "I could not find that order."}
    if order and _topic(message) == "refund":
        reason = refund_violation(order, order["amount"])
        if reason is None:
            return {**out, "decision": "refund", "amount": order["amount"], "answer": "Your refund is on its way."}
        return {**out, "decision": "escalate" if "human" in reason else "deny", "answer": reason}
    if order:
        return {**out, "answer": f"Your order is {order['status']}."}
    policy = next((o["result"]["policy"] for o in obs if o["tool"] == "search_policy" and "result" in o), "")
    return {**out, "answer": policy}


def _next_lookup(message: str, obs: list[dict], tools: set[str]) -> dict | None:
    done = {o["tool"] for o in obs}
    order_id, topic = _ORDER_ID.search(message), _topic(message)
    if "get_order" in tools - done and order_id:
        return {"tool": "get_order", "args": {"order_id": order_id.group()}}
    if "search_policy" in tools - done and topic:
        return {"tool": "search_policy", "args": {"topic": topic}}
    return None


def respond(prompt: str, system: str | None) -> str:
    role, message = role_of(system), _tag(prompt, "customer")
    if role == "supervisor":
        agents = (["order"] if _ORDER_ID.search(message) else []) + (["policy"] if _topic(message) else [])
        return json.dumps({"agents": agents})
    if role in {"order", "policy"}:
        tool = {"order": "get_order", "policy": "search_policy"}[role]
        step = _next_lookup(message, json.loads(_tag(prompt, "observations")), {tool})
        return json.dumps(step or {"final": {"done": True}})
    if role == "resolver":
        return json.dumps(_decide(message, json.loads(_tag(prompt, "findings"))))
    if role == "reviewer":
        proposal = json.loads(_tag(prompt, "proposal"))
        reason = refund_violation(_order(json.loads(_tag(prompt, "findings"))), proposal["amount"])
        return json.dumps({"approve": reason is None, "reason": reason or "all conditions hold"})
    if role == "single":
        obs = json.loads(_tag(prompt, "observations"))
        if any(o["tool"] == "issue_refund" and "result" in o for o in obs):
            return json.dumps({"final": {"decision": "refund", "answer": "Your refund is on its way."}})
        step = _next_lookup(message, obs, {"get_order", "search_policy"})
        if step:
            return json.dumps(step)
        d = _decide(message, obs)
        if d["decision"] == "refund":
            return json.dumps({"tool": "issue_refund", "args": {"order_id": d["order_id"], "amount": d["amount"]}})
        return json.dumps({"final": {"decision": d["decision"], "answer": d["answer"]}})
    raise ValueError(f"mock has no behaviour for role {role!r}")
