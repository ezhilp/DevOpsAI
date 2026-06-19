from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool

from runtimes.aws.agents.supervisor.app.agentcore_client import invoke_discovered_agent
from runtimes.aws.agents.supervisor.app.config import (
    ACTION_AGENT_REGISTRY_QUERY,
    ADMIN_AGENT_REGISTRY_QUERY,
    AGENT_NAME,
    AWS_REGION,
    BEDROCK_MODEL_ID,
    LLM_PROVIDER,
    READ_AGENT_REGISTRY_QUERY,
)
from runtimes.aws.agents.supervisor.app.logging_config import get_logger


logger = get_logger(__name__)

SYSTEM_PROMPT = """You are the Kubernetes supervisor agent.

Route each user request to exactly one specialized child agent unless the user explicitly asks for a multi-step workflow.
Use the read agent for inspection, listing, logs, describes, troubleshooting, and status questions.
Use the action agent for workload operations such as restart, rollout restart, scale, apply, patch, update, create, or delete.
Use the admin agent for privileged cluster administration such as cordon, uncordon, drain, node administration, namespace administration, and policy-level operations.
Do not answer Kubernetes facts from memory. Call the appropriate child agent discovered from AgentCore Registry and summarize the child response.
"""


@tool
async def call_read_agent(prompt: str, namespace: str | None = None) -> str:
    """Discover and invoke the Kubernetes read agent through AgentCore Runtime using IAM."""
    result = await invoke_discovered_agent(
        agent_name="read",
        prompt=prompt,
        namespace=namespace,
        registry_query=READ_AGENT_REGISTRY_QUERY,
    )
    return json.dumps(result, default=str)


@tool
async def call_action_agent(prompt: str, namespace: str | None = None) -> str:
    """Discover and invoke the Kubernetes action agent through AgentCore Runtime using IAM."""
    result = await invoke_discovered_agent(
        agent_name="action",
        prompt=prompt,
        namespace=namespace,
        registry_query=ACTION_AGENT_REGISTRY_QUERY,
    )
    return json.dumps(result, default=str)


@tool
async def call_admin_agent(prompt: str, namespace: str | None = None) -> str:
    """Discover and invoke the Kubernetes admin agent through AgentCore Runtime using IAM."""
    result = await invoke_discovered_agent(
        agent_name="admin",
        prompt=prompt,
        namespace=namespace,
        registry_query=ADMIN_AGENT_REGISTRY_QUERY,
    )
    return json.dumps(result, default=str)


def add_namespace(prompt: str, namespace: str | None) -> str:
    if namespace:
        return f"{prompt}\n\nNamespace: {namespace}"
    return prompt


def model_config() -> dict[str, Any]:
    return {
        "provider": "bedrock",
        "model": BEDROCK_MODEL_ID,
        "region": AWS_REGION,
        "usage": "AgentCore Amazon Nova Lite",
    }


async def invoke(prompt: str, namespace: str | None = None) -> tuple[str, dict[str, Any], dict[str, Any], list[str]]:
    tools = [call_read_agent, call_action_agent, call_admin_agent]
    available_tools = [tool.name for tool in tools]
    llm = create_llm()

    from langgraph.prebuilt import create_react_agent

    agent = create_react_agent(llm, tools, prompt=SYSTEM_PROMPT)
    user_prompt = add_namespace(prompt, namespace)

    logger.info(
        "Invoking %s with provider '%s' and AgentCore child-agent tools: %s",
        AGENT_NAME,
        LLM_PROVIDER,
        ", ".join(available_tools),
    )
    response = await agent.ainvoke({"messages": [("user", user_prompt)]})
    tool_used, tool_outputs = extract_tool_results(response)
    answer = extract_final_answer(response)

    return (
        tool_used,
        {
            "answer": answer,
            "tool_outputs": tool_outputs,
        },
        model_config(),
        available_tools,
    )


def create_llm() -> Any:
    from langchain_aws import ChatBedrockConverse

    return ChatBedrockConverse(
        model=BEDROCK_MODEL_ID,
        region_name=AWS_REGION,
        temperature=0,
    )


def extract_tool_results(response: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    messages = response.get("messages", [])
    tool_outputs: list[dict[str, Any]] = []
    for message in messages:
        message_type = getattr(message, "type", None)
        if message_type != "tool":
            continue
        tool_outputs.append(
            {
                "tool": getattr(message, "name", None) or "",
                "content": parse_content(getattr(message, "content", "")),
            }
        )

    tool_used = tool_outputs[-1]["tool"] if tool_outputs else ""
    return tool_used, tool_outputs


def extract_final_answer(response: dict[str, Any]) -> str:
    messages = response.get("messages", [])
    for message in reversed(messages):
        message_type = getattr(message, "type", None)
        if message_type == "ai":
            content = getattr(message, "content", "")
            return content if isinstance(content, str) else json.dumps(content, default=str)
    return ""


def parse_content(content: Any) -> Any:
    if not isinstance(content, str):
        return content
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return content
