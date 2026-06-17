from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, HttpUrl

from app.agent import invoke
from app.config import (
    AGENT_NAME,
    AGENT_URL,
    AGENTCORE_AGENT_ALIAS_ID,
    AGENTCORE_AGENT_ID,
    DEFAULT_NAMESPACE,
    ENVIRONMENT,
    LLM_PROVIDER,
    MCP_SERVER_URL,
)
from app.logging_config import get_logger


logger = get_logger(__name__)
app = FastAPI(title="AgentCore K8s Admin Agent", version="0.1.0")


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
    mcp_server_url: str
    available_tools: list[str]


class AgentCardCapabilities(BaseModel):
    streaming: bool = False
    push_notifications: bool = Field(default=False, alias="pushNotifications")
    state_transition_history: bool = Field(default=False, alias="stateTransitionHistory")


class AgentCardSkill(BaseModel):
    id: str
    name: str
    description: str
    tags: list[str]
    examples: list[str]


class AgentCard(BaseModel):
    name: str
    description: str
    version: str
    url: HttpUrl
    protocol_version: str = Field(alias="protocolVersion")
    capabilities: AgentCardCapabilities
    default_input_modes: list[str] = Field(alias="defaultInputModes")
    default_output_modes: list[str] = Field(alias="defaultOutputModes")
    skills: list[AgentCardSkill]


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
        "mcp_server_url": MCP_SERVER_URL,
        "admin_only": True,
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
            prompt = "list available Kubernetes admin tools"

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

    logger.info("Routing admin prompt through MCP")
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
        mcp_server_url=MCP_SERVER_URL,
        available_tools=available_tools,
    )


@app.get("/.well-known/agent-card.json")
def agent_card() -> dict[str, Any]:
    card = AgentCard.model_validate({
        "name": AGENT_NAME,
        "description": "Privileged Kubernetes administration agent",
        "version": "1.0.0",
        "url": AGENT_URL,
        "protocolVersion": "0.3.0",
        "capabilities": {
            "streaming": False,
            "pushNotifications": False,
            "stateTransitionHistory": False,
        },
        "defaultInputModes": ["text/plain", "application/json"],
        "defaultOutputModes": ["text/plain", "application/json"],
        "skills": [
            {
                "id": "k8s-admin-operations",
                "name": "Kubernetes privileged administration",
                "description": "Performs privileged Kubernetes administration such as deleting resources, patching resources, applying manifests, creating namespaces, and updating RBAC.",
                "tags": ["kubernetes", "eks", "admin", "privileged", "rbac", "manifests"],
                "examples": [
                    "Delete pod api-123 in namespace default",
                    "Apply this Kubernetes manifest in namespace devops",
                    "Create namespace qa",
                    "Patch deployment api in namespace default with replicas 3",
                    "Grant developer view role in namespace devops",
                ],
            },
        ],
    })
    return card.model_dump(mode="json", by_alias=True)
