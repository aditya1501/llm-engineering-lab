"""One agent: a bounded loop of model call, tool call, observation."""

from __future__ import annotations

from dataclasses import dataclass, field

from llm_lab.parsing import ParseError, extract_json
from llm_lab.providers import LLMProvider
from multiagent.prompts import worker_prompt, worker_system
from multiagent.tools import Toolbox, ToolError


class AgentFailure(Exception):
    """The agent could not finish. Callers must treat the task as unresolved."""


@dataclass
class Trace:
    """What happened, in order. One per task and per parallel branch."""

    events: list[dict] = field(default_factory=list)
    llm_calls: int = 0
    tokens: int = 0

    def add(self, agent: str, event: str, detail: object = None) -> None:
        self.events.append({"agent": agent, "event": event, "detail": detail})

    def merge(self, other: Trace) -> None:
        self.events += other.events
        self.llm_calls += other.llm_calls
        self.tokens += other.tokens


def ask_json(llm: LLMProvider, role: str, system: str, prompt: str, trace: Trace, attempts: int) -> dict:
    """Call the model until it returns a JSON object, at most `attempts` times."""
    for _ in range(attempts):
        trace.llm_calls += 1
        try:
            resp = llm.complete(prompt, system)
            trace.tokens += resp.input_tokens + resp.output_tokens
            return extract_json(resp.text)
        except (ParseError, TimeoutError, ConnectionError) as e:
            trace.add(role, "llm_error", type(e).__name__)
    raise AgentFailure(f"{role}: no usable reply after {attempts} attempt(s)")


def run_agent(
    llm: LLMProvider, role: str, message: str, tools: Toolbox, trace: Trace, max_steps: int = 6, attempts: int = 3
) -> tuple[dict, list[dict]]:
    """Return (final answer, observations). Raises AgentFailure at the step limit."""
    system = worker_system(role, sorted(tools.allowed))
    observations: list[dict] = []
    for _ in range(max_steps):
        reply = ask_json(llm, role, system, worker_prompt(message, observations), trace, attempts)
        if isinstance(reply.get("final"), dict):
            return reply["final"], observations
        name, args = str(reply.get("tool")), reply.get("args")
        args = args if isinstance(args, dict) else {}
        try:
            result: dict = {"result": tools.call(name, args)}
            trace.add(role, "tool_ok", name)
        except ToolError as e:
            result = {"error": str(e)}
            trace.add(role, "tool_error", f"{name}: {e}")
        observations.append({"tool": name, "args": args, **result})
    raise AgentFailure(f"{role}: step limit of {max_steps} reached")
