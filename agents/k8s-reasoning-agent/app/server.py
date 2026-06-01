from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.app import DEFAULT_THREAD_ID, call_agent


app = FastAPI(
    title="Kubernetes Reasoning Agent",
    version="0.1.0",
)


class ReasoningRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="User prompt for the agent.")
    thread_id: str = Field(
        default=DEFAULT_THREAD_ID,
        description="LangGraph thread id for checkpointed conversation state.",
    )


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "tool_source": "mcp",
    }


@app.post("/reason")
async def reason(request: ReasoningRequest) -> dict[str, Any]:
    return await call_agent(
        request.prompt,
        thread_id=request.thread_id,
    )
