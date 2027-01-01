"""A scripted model that streams tokens and counts how many it produced. Every token produced is a token paid for."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator


class ScriptedModel:
    def __init__(self, tokens: int = 200, delay_s: float = 0.02, fail_at: int | None = None, stall_at: int | None = None) -> None:
        self.tokens, self.delay_s, self.fail_at, self.stall_at = tokens, delay_s, fail_at, stall_at
        self.produced = 0
        self.closed = False

    async def stream(self) -> AsyncIterator[str]:
        try:
            for i in range(self.tokens):
                if i == self.fail_at:
                    raise ConnectionError("upstream connection reset")
                await asyncio.sleep(3600 if i == self.stall_at else self.delay_s)
                self.produced += 1
                yield f"t{i} "
        finally:
            self.closed = True
