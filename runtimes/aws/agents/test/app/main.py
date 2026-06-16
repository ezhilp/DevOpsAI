from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from app.agent import invoke
from app.config import (
    AGENT_NAME,
    AGENTCORE_AGENT_ALIAS_ID,
    AGENTCORE_AGENT_ID,
    DEFAULT_NAMESPACE,
    ENVIRONMENT,
    LLM_PROVIDER,
)
from app.logging_config import get_logger


logger = get_logger(__name__)
app = FastAPI(title="AgentCore Test K8s Read Runtime", version="0.1.0")


class InvokeRequest(BaseModel):
    prompt: str
    namespace: str | None = None


class InvokeResponse(BaseModel):
    agent: str
    agentcore_agent_id: str | None
    agentcore_agent_alias_id: str | None
    tool_used: str
    result: dict[str, Any]
    model: dict[str, Any]


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "agent": AGENT_NAME,
        "agentcore_agent_id": AGENTCORE_AGENT_ID or None,
        "agentcore_agent_alias_id": AGENTCORE_AGENT_ALIAS_ID or None,
        "default_namespace": DEFAULT_NAMESPACE,
        "environment": ENVIRONMENT,
        "llm_provider": LLM_PROVIDER,
        "read_only": True,
    }

@app.get("/ping")
async def ping():
    return {"status": "healthy"}

@app.post("/invocations")
async def invocations(request: Request):
    try:
        payload = await request.json()
        logger.info("AgentCore /invocations payload: %s", payload)

        prompt = (
            payload.get("prompt")
            or payload.get("inputText")
            or payload.get("input")
            or payload.get("message")
            or payload.get("text")
        )

        if isinstance(prompt, dict):
            prompt = prompt.get("content") or str(prompt)

        if not prompt:
            prompt = "get pod list"

        namespace = payload.get("namespace") or DEFAULT_NAMESPACE

        invoke_request = InvokeRequest(
            prompt=str(prompt),
            namespace=namespace,
        )

        return await invoke_agent(invoke_request)

    except Exception as exc:
        logger.exception("Failed to handle AgentCore /invocations request")
        raise HTTPException(status_code=500, detail=str(exc))

@app.post("/invoke")
async def invoke_agent(request: InvokeRequest) -> InvokeResponse:
    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="prompt is required")

    logger.info("Routing read-only prompt")
    tool_used, result, model = invoke(
        request.prompt,
        namespace=request.namespace,
    )
    return InvokeResponse(
        agent=AGENT_NAME,
        agentcore_agent_id=AGENTCORE_AGENT_ID or None,
        agentcore_agent_alias_id=AGENTCORE_AGENT_ALIAS_ID or None,
        tool_used=tool_used,
        result=result,
        model=model,
    )
