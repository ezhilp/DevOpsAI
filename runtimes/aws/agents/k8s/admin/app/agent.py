from __future__ import annotations

import json
from typing import Any

from app.config import (
    AGENT_NAME,
    AWS_REGION,
    BEDROCK_MODEL_ID,
    LLM_PROVIDER,
    MCP_SERVER_NAME,
    MCP_SERVER_URL,
)
from app.logging_config import get_logger


logger = get_logger(__name__)

SYSTEM_PROMPT = """You are a Kubernetes admin agent.

Use the provided MCP admin tools only when the user explicitly asks for Kubernetes administrative operations.
Before calling an admin tool, identify the target resource, namespace when applicable, and requested admin operation from the user prompt.
Do not inspect unrelated resources unless the operation requires resolving an ambiguous target.
Do not invent Kubernetes data. If a tool is needed, call it.
After a tool returns, summarize exactly what admin operation was attempted and include the tool result.
"""


def model_config() -> dict[str, Any]:
    return {
        "provider": "bedrock",
        "model": BEDROCK_MODEL_ID,
        "region": AWS_REGION,
        "usage": "AgentCore Amazon Nova Lite",
    }


async def invoke(prompt: str, namespace: str | None = None) -> tuple[str, dict[str, Any], dict[str, Any], list[str]]:
    tools = await load_mcp_tools()
    available_tools = [tool.name for tool in tools]
    llm = create_llm()

    from langgraph.prebuilt import create_react_agent

    agent = create_react_agent(llm, tools, prompt=SYSTEM_PROMPT)
    user_prompt = prompt
    if namespace:
        user_prompt = f"{prompt}\n\nNamespace: {namespace}"

    logger.info(
        "Invoking %s with provider '%s', MCP URL '%s', and MCP tools: %s",
        AGENT_NAME,
        LLM_PROVIDER,
        MCP_SERVER_URL,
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


async def load_mcp_tools() -> list[Any]:
    from langchain_mcp_adapters.client import MultiServerMCPClient

    client = MultiServerMCPClient(
        {
            MCP_SERVER_NAME: {
                "transport": "streamable_http",
                "url": MCP_SERVER_URL,
            }
        }
    )
    return await client.get_tools()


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
