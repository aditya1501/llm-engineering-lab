"""Pass tokens from a model to a client. The two can run at very different speeds.

naive_relay    reads the model as fast as it can into an unlimited queue
guarded_relay  limited queue, idle timeout, clear final event, and it stops the model when the client leaves
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import suppress
from dataclasses import dataclass

_END = object()


@dataclass
class Stats:
    peak_buffer: int = 0


@dataclass(frozen=True)
class Event:
    kind: str  # token | done | error
    data: str = ""

    def sse(self) -> str:
        """Server-Sent Events format. JSON keeps newlines inside a token from ending the event early."""
        return f"event: {self.kind}\ndata: {json.dumps({'text': self.data}, ensure_ascii=False)}\n\n"


async def naive_relay(tokens: AsyncIterator[str], stats: Stats) -> AsyncIterator[Event]:
    queue: asyncio.Queue = asyncio.Queue()

    async def pump() -> None:
        try:
            async for token in tokens:
                queue.put_nowait(token)
                stats.peak_buffer = max(stats.peak_buffer, queue.qsize())
        finally:
            queue.put_nowait(_END)  # an error and a normal end look the same to the client

    task = asyncio.create_task(pump())
    task.add_done_callback(lambda t: t.cancelled() or t.exception())
    while (item := await queue.get()) is not _END:
        yield Event("token", item)


async def guarded_relay(tokens: AsyncIterator[str], stats: Stats, buffer: int = 16, idle_timeout_s: float = 10) -> AsyncIterator[Event]:
    if buffer < 1:
        raise ValueError("buffer must be at least 1")
    queue: asyncio.Queue = asyncio.Queue(maxsize=buffer)

    async def pump() -> None:
        try:
            async for token in tokens:
                await queue.put(token)  # waits when the client is behind, which pauses the model
                stats.peak_buffer = max(stats.peak_buffer, queue.qsize())
            await queue.put(_END)
        except Exception as e:
            await queue.put(e)

    task = asyncio.create_task(pump())
    try:
        while True:
            try:
                item = await asyncio.wait_for(queue.get(), idle_timeout_s)
            except asyncio.TimeoutError:
                yield Event("error", "the model stopped responding")
                return
            if item is _END:
                yield Event("done")
                return
            if isinstance(item, Exception):
                yield Event("error", "the model failed")  # details belong in the log, not in the browser
                return
            yield Event("token", item)
    finally:
        # Runs on every exit, including when the client disconnects and this generator is closed.
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        if hasattr(tokens, "aclose"):
            await tokens.aclose()
