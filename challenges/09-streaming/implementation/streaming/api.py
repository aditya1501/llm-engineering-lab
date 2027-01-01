"""Streaming endpoint: uvicorn streaming.api:app, then curl -N 'localhost:8000/stream?tokens=50'"""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import FastAPI, Query
from fastapi.responses import StreamingResponse

from streaming.model import ScriptedModel
from streaming.relay import Stats, guarded_relay

app = FastAPI(title="Streaming demo")
app.state.make_model = lambda tokens: ScriptedModel(tokens)


@app.get("/stream")
async def stream(tokens: int = Query(50, ge=1, le=2000)) -> StreamingResponse:
    model = app.state.make_model(tokens)

    async def body() -> AsyncIterator[str]:
        events = guarded_relay(model.stream(), Stats())
        try:
            async for event in events:
                yield event.sse()
        finally:
            await events.aclose()  # do not leave cleanup to the garbage collector

    # X-Accel-Buffering stops nginx from holding the whole answer back
    return StreamingResponse(body(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
