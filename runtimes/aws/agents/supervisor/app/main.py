from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from runtimes.aws.agents.supervisor.app.agent import invoke
from runtimes.aws.agents.supervisor.app.config import (
    ACTION_AGENT_REGISTRY_QUERY,
    ADMIN_AGENT_REGISTRY_QUERY,
    AGENT_NAME,
    AGENT_REGISTRY_IDS,
    AGENTCORE_AGENT_ALIAS_ID,
    AGENTCORE_AGENT_ID,
    DEFAULT_NAMESPACE,
    ENVIRONMENT,
    LLM_PROVIDER,
    READ_AGENT_REGISTRY_QUERY,
)
from runtimes.aws.agents.supervisor.app.logging_config import get_logger


logger = get_logger(__name__)
app = FastAPI(title="AgentCore K8s Supervisor Agent", version="0.1.0")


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
    child_agents: dict[str, str]
    available_tools: list[str]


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
        "child_agents": child_agents(),
    }


@app.get("/ping")
async def ping() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/invocations")
async def invocations(request: Request) -> InvokeResponse:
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

        return await invoke_agent(
            InvokeRequest(
                prompt=str(prompt),
                namespace=payload.get("namespace"),
            )
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to handle AgentCore /invocations request")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/invoke")
async def invoke_agent(request: InvokeRequest) -> InvokeResponse:
    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="prompt is required")

    logger.info("Routing Kubernetes prompt through supervisor child-agent tools")
    tool_used, result, model, available_tools = await invoke(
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
        child_agents=child_agents(),
        available_tools=available_tools,
    )


def child_agents() -> dict[str, str]:
    return {
        "registry_ids": ",".join(AGENT_REGISTRY_IDS),
        "read": READ_AGENT_REGISTRY_QUERY,
        "action": ACTION_AGENT_REGISTRY_QUERY,
        "admin": ADMIN_AGENT_REGISTRY_QUERY,
    }
