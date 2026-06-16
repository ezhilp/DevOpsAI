from __future__ import annotations

import re
from typing import Any, Callable, TypedDict

from langgraph.graph import END, StateGraph

from app.config import (
    AGENT_NAME,
    AWS_REGION,
    BEDROCK_MODEL_ID,
    DEFAULT_NAMESPACE,
    LLM_PROVIDER,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
)
from app.logging_config import get_logger
from app.tools.k8s_read_tools import (
    get_deployment_details,
    get_pod_details,
    list_deployments,
    list_pods,
)


logger = get_logger(__name__)
ToolFn = Callable[..., dict[str, Any]]


class AgentState(TypedDict, total=False):
    prompt: str
    namespace: str
    tool_used: str
    result: dict[str, Any]
    model: dict[str, Any]


def initialize_agent() -> Any:
    """Build the env-configured LangGraph read agent."""
    workflow = StateGraph(AgentState)
    workflow.add_node("model_config", model_config_node)
    workflow.add_node("read_tool", read_tool_node)
    workflow.set_entry_point("model_config")
    workflow.add_edge("model_config", "read_tool")
    workflow.add_edge("read_tool", END)
    logger.info("Initialized %s with LangGraph and provider '%s'", AGENT_NAME, LLM_PROVIDER)
    return workflow.compile()


def model_config_node(state: AgentState) -> AgentState:
    return {
        **state,
        "model": model_config(),
    }


def read_tool_node(state: AgentState) -> AgentState:
    tool_name, tool, requires_name = route_prompt(state["prompt"])
    namespace = state.get("namespace") or _extract_after(state["prompt"], "namespace") or DEFAULT_NAMESPACE
    if requires_name:
        result = tool(name=_extract_name(state["prompt"]), namespace=namespace)
    else:
        result = tool(namespace=namespace)
    return {
        **state,
        "namespace": namespace,
        "tool_used": tool_name,
        "result": result,
    }


def model_config() -> dict[str, Any]:
    if LLM_PROVIDER == "ollama":
        return {
            "provider": "ollama",
            "model": OLLAMA_MODEL,
            "base_url": OLLAMA_BASE_URL,
            "usage": "local testing",
        }
    return {
        "provider": "bedrock",
        "model": BEDROCK_MODEL_ID,
        "region": AWS_REGION,
        "usage": "AgentCore Amazon Nova Lite",
    }


def route_prompt(prompt: str) -> tuple[str, ToolFn, bool]:
    normalized = prompt.lower()
    if "pod details" in normalized or "describe pod" in normalized:
        return "get_pod_details", get_pod_details, True
    if "deployment details" in normalized or "describe deployment" in normalized:
        return "get_deployment_details", get_deployment_details, True
    if "list pods" in normalized or "get pods" in normalized or "pod list" in normalized:
        return "list_pods", list_pods, False
    if "list deployments" in normalized or "get deployments" in normalized:
        return "list_deployments", list_deployments, False
    return "list_pods", list_pods, False


def invoke(prompt: str, namespace: str | None = None) -> tuple[str, dict[str, Any], dict[str, Any]]:
    result = graph.invoke(
        {
            "prompt": prompt,
            "namespace": namespace or "",
        }
    )
    return result["tool_used"], result["result"], result["model"]


def _extract_name(prompt: str) -> str:
    patterns = [
        r"\b(?:pod|deployment)\s+([A-Za-z0-9_.:-]+)",
        r"\bname\s+([A-Za-z0-9_.:-]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, prompt, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip(".,")
    return "unknown"


def _extract_after(prompt: str, label: str) -> str | None:
    match = re.search(rf"\b{re.escape(label)}\s+([A-Za-z0-9_.:-]+)", prompt, flags=re.IGNORECASE)
    return match.group(1).strip(".,") if match else None


graph = initialize_agent()
