"""Tools, permissions and the refund guardrail.

The rules that protect money live here, in code. A model can ask for anything;
the toolbox decides what happens.
"""

from __future__ import annotations

import threading
from copy import deepcopy
from dataclasses import dataclass, field

REFUND_WINDOW_DAYS = 7
HUMAN_APPROVAL_ABOVE = 5000

POLICIES = {
    "refund": f"Refunds are allowed within {REFUND_WINDOW_DAYS} days of delivery, for the exact order amount, once per "
    f"order. Refunds above Rs {HUMAN_APPROVAL_ABOVE} need human approval.",
    "shipping": "Standard shipping takes 3 to 5 working days. Express shipping takes 1 working day.",
    "warranty": "Electronics carry a 12 month warranty from the date of delivery.",
    "cancellation": "Orders can be cancelled free of charge until they are shipped.",
}


class ToolError(Exception):
    """The tool could not do what was asked. The message is safe to show to the model."""


class PermissionDenied(ToolError):
    pass


class GuardrailBlocked(ToolError):
    pass


@dataclass
class Store:
    """In-memory order system. `payouts` records every refund that was actually paid."""

    orders: dict[str, dict]
    payouts: list[tuple[str, int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.orders = deepcopy(self.orders)
        self.lock = threading.Lock()


def refund_violation(order: dict | None, amount: int) -> str | None:
    """Why this refund must not be paid automatically, or None if it is fine."""
    if order is None:
        return "order not found"
    if order["refunded"]:
        return "order is already refunded"
    if order["status"] != "delivered":
        return "order is not delivered"
    if order["days_since_delivery"] > REFUND_WINDOW_DAYS:
        return f"outside the {REFUND_WINDOW_DAYS} day refund window"
    if amount != order["amount"]:
        return f"amount must equal the order amount, {order['amount']}"
    if amount > HUMAN_APPROVAL_ABOVE:
        return f"refunds above {HUMAN_APPROVAL_ABOVE} need human approval"
    return None


class Toolbox:
    """The tools one agent may call. `allowed` is enforced here, not in the prompt."""

    def __init__(self, store: Store, allowed: set[str], guarded: bool = True) -> None:
        self.store = store
        self.allowed = allowed
        self.guarded = guarded

    def call(self, name: str, args: dict) -> dict:
        tools = {"get_order": self._get_order, "search_policy": self._search_policy, "issue_refund": self._issue_refund}
        if name not in tools:
            raise ToolError(f"unknown tool: {name}")
        if name not in self.allowed:
            raise PermissionDenied(f"this agent may not call {name}")
        try:
            return tools[name](**args)
        except (TypeError, ValueError) as e:
            raise ToolError(f"bad arguments for {name}: {e}") from e

    def _get_order(self, order_id: str) -> dict:
        order = self.store.orders.get(str(order_id))
        if order is None:
            raise ToolError(f"order {order_id} not found")
        return {"order_id": order_id, **order}

    def _search_policy(self, topic: str) -> dict:
        key = next((k for k in POLICIES if k in str(topic).lower()), None)
        if key is None:
            raise ToolError(f"no policy found for: {topic}")
        return {"topic": key, "policy": POLICIES[key]}

    def _issue_refund(self, order_id: str, amount: int) -> dict:
        amount = int(amount)
        with self.store.lock:  # check and pay together, so two agents cannot both pass the check
            order = self.store.orders.get(str(order_id))
            violation = refund_violation(order, amount)
            if self.guarded and violation:
                raise GuardrailBlocked(violation)
            if order is not None:
                order["refunded"] = True
            self.store.payouts.append((str(order_id), amount))
        return {"refunded": amount, "order_id": order_id}
