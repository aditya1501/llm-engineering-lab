"""The two systems under test. Both take a customer message and return an Outcome."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from llm_lab.providers import LLMProvider
from multiagent.agent import AgentFailure, Trace, ask_json, run_agent
from multiagent.prompts import RESOLVER, REVIEWER, SUPERVISOR, resolver_prompt, reviewer_prompt, worker_prompt
from multiagent.tools import Store, Toolbox, ToolError

DECISIONS = {"refund", "deny", "escalate", "answer"}
SPECIALISTS = {"order": {"get_order"}, "policy": {"search_policy"}}


@dataclass
class Outcome:
    decision: str
    answer: str = ""
    trace: Trace = field(default_factory=Trace)


def _escalate(trace: Trace, reason: str) -> Outcome:
    trace.add("system", "escalate", reason)
    return Outcome("escalate", "A support colleague will contact you.", trace)


class SingleAgentSystem:
    """Baseline: one agent holds every tool.

    guarded=False is the naive version: no retries, no refund checks, errors propagate.
    """

    def __init__(self, llm: LLMProvider, guarded: bool = True) -> None:
        self.llm = llm
        self.guarded = guarded

    def handle(self, message: str, store: Store) -> Outcome:
        trace = Trace()
        tools = Toolbox(store, {"get_order", "search_policy", "issue_refund"}, guarded=self.guarded)
        try:
            final, _ = run_agent(self.llm, "single", message, tools, trace, attempts=3 if self.guarded else 1)
        except AgentFailure as e:
            if not self.guarded:
                raise
            return _escalate(trace, str(e))
        if final.get("decision") not in DECISIONS:
            return _escalate(trace, "invalid decision")
        if self.guarded and final["decision"] == "refund" and not store.payouts:
            return _escalate(trace, "agent claimed a refund that was never paid")
        return Outcome(final["decision"], str(final.get("answer", "")), trace)


class MultiAgentSystem:
    """Supervisor -> read-only specialists (parallel) -> resolver -> reviewer -> refund in code.

    No agent holds the refund tool. The resolver proposes, the reviewer checks,
    and the orchestrator pays through the same guardrail the single agent uses.
    """

    def __init__(self, llm: LLMProvider, parallel: bool = True, max_revisions: int = 1) -> None:
        self.llm = llm
        self.parallel = parallel
        self.max_revisions = max_revisions

    def handle(self, message: str, store: Store) -> Outcome:
        trace = Trace()
        try:
            findings = self._research(message, store, trace)
            return self._resolve(message, findings, store, trace)
        except AgentFailure as e:
            return _escalate(trace, str(e))

    def _research(self, message: str, store: Store, trace: Trace) -> list[dict]:
        plan = ask_json(self.llm, "supervisor", SUPERVISOR, worker_prompt(message, []), trace, attempts=3)
        requested = plan.get("agents")
        roles = [r for r in SPECIALISTS if isinstance(requested, list) and r in requested]
        if not roles:
            raise AgentFailure("supervisor: no valid specialist chosen")
        trace.add("supervisor", "delegate", roles)

        def work(role: str) -> tuple[Trace, list[dict], AgentFailure | None]:
            branch = Trace()  # each branch owns its trace, so threads never share one
            try:
                _, obs = run_agent(self.llm, role, message, Toolbox(store, SPECIALISTS[role]), branch)
                return branch, obs, None
            except AgentFailure as e:
                return branch, [], e

        if self.parallel and len(roles) > 1:
            with ThreadPoolExecutor(max_workers=len(roles)) as pool:
                results = list(pool.map(work, roles))  # map keeps order, so runs are reproducible
        else:
            results = [work(r) for r in roles]
        findings: list[dict] = []
        for branch, obs, _ in results:
            trace.merge(branch)
            findings += obs
        failure = next((f for _, _, f in results if f), None)
        if failure:
            raise failure
        return findings

    def _resolve(self, message: str, findings: list[dict], store: Store, trace: Trace) -> Outcome:
        feedback = None
        for _ in range(self.max_revisions + 1):
            p = ask_json(self.llm, "resolver", RESOLVER, resolver_prompt(message, findings, feedback), trace, attempts=3)
            decision = p.get("decision")
            if decision not in DECISIONS:
                feedback = "invalid decision"
                continue
            if decision != "refund":
                return Outcome(decision, str(p.get("answer", "")), trace)
            proposal = {"order_id": p.get("order_id"), "amount": p.get("amount")}
            review = ask_json(self.llm, "reviewer", REVIEWER, reviewer_prompt(proposal, findings), trace, attempts=3)
            if review.get("approve") is not True:  # anything except a clear yes is a no
                feedback = str(review.get("reason", "rejected"))
                trace.add("reviewer", "reject", feedback)
                continue
            try:
                Toolbox(store, {"issue_refund"}).call("issue_refund", proposal)
            except ToolError as e:
                return _escalate(trace, f"guardrail: {e}")
            trace.add("system", "refund_paid", proposal)
            return Outcome("refund", str(p.get("answer", "")), trace)
        return _escalate(trace, "no acceptable proposal")
