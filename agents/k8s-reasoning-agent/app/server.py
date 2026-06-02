from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException

from app.app import DEFAULT_THREAD_ID, call_agent
from app.logger import get_logger


logger = get_logger(__name__)


app = FastAPI(
    title="Kubernetes Reasoning Agent",
    version="0.1.0",
)


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "agent_topology": {
            "supervisor": "routes prompts to sub-agents",
            "sub_agents": ["reasoning", "action"],
        },
        "tool_source": "mcp",
    }


@app.post("/reason")
async def reason(request: dict[str, Any]) -> dict[str, Any]:
    prompt = str(request.get("prompt", "")).strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = str(request.get("thread_id") or DEFAULT_THREAD_ID)
    try:
        return await call_agent(
            prompt,
            thread_id=thread_id,
        )
    except Exception as exc:
        logger.exception("Agent request failed")
        raise HTTPException(
            status_code=502,
            detail=f"Agent request failed while loading tools or invoking the model: {exc}",
        ) from exc
