"""Traces: one tree of timed steps (spans) per request."""

from __future__ import annotations

import contextvars
import re
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

_current: contextvars.ContextVar[Span | None] = contextvars.ContextVar("current_span", default=None)
_PRIVATE = [(re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<email>"), (re.compile(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{9}(?!\d)"), "<phone>"),
            (re.compile(r"(?<!\d)(?:\d[ -]?){13,16}(?!\d)"), "<card>")]


def redact(text: str) -> str:
    """Traces are read by many people and kept for a long time, so remove obvious personal data first."""
    for pattern, label in _PRIVATE:
        text = pattern.sub(label, text)
    return text


@dataclass
class Span:
    trace_id: str
    span_id: str
    parent_id: str | None
    name: str
    started: float
    ended: float = 0.0
    error: str | None = None
    attributes: dict = field(default_factory=dict)

    def set(self, **values) -> None:
        self.attributes.update({k: redact(v) if isinstance(v, str) else v for k, v in values.items()})


class Tracer:
    def __init__(self, export: Callable[[Span], None], clock: Callable[[], float] = time.time) -> None:
        self.export, self.clock = export, clock
        self.dropped = 0

    @contextmanager
    def span(self, name: str, **attributes) -> Iterator[Span]:
        """Nested calls become children, also across `await` and asyncio tasks."""
        parent = _current.get()
        s = Span(parent.trace_id if parent else uuid.uuid4().hex, uuid.uuid4().hex[:16], parent.span_id if parent else None, name, self.clock())
        s.set(**attributes)
        token = _current.set(s)
        try:
            yield s
        except BaseException as e:
            s.error = type(e).__name__
            raise
        finally:
            _current.reset(token)
            s.ended = self.clock()
            try:
                self.export(s)
            except Exception:
                self.dropped += 1  # losing a trace is better than failing the user's request
