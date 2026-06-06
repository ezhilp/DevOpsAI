from __future__ import annotations

import asyncio
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from app.agents.agent_config import build_agent_config
from app.agents.state import SupervisorState
from app.config import ACTION_SYSTEM_PROMPT, LLM_PROVIDER
from app.config.logger import get_logger
from app.factory.llm_factory import get_llm
from app.tools.tools import get_action_tools


logger = get_logger(__name__)

action_agent = None
action_agent_lock = asyncio.Lock()
action_checkpointer = MemorySaver()


async def get_action_agent():
    global action_agent

    if action_agent is not None:
        return action_agent

    async with action_agent_lock:
        if action_agent is not None:
            return action_agent

        tools = await get_action_tools()
        logger.info("Loaded %s Kubernetes action tools", len(tools))
        if not tools:
            raise RuntimeError("No Kubernetes action tools were loaded from the action/admin MCP servers")

        action_agent = create_react_agent(
            model=get_llm(LLM_PROVIDER),
            tools=tools,
            prompt=ACTION_SYSTEM_PROMPT,
            checkpointer=action_checkpointer,
        )
        logger.info("K8s action sub-agent initialized")
        return action_agent


async def create_action_agent(user_context: dict[str, Any] | None = None):
    tools = await get_action_tools(user_context)
    logger.info("Loaded %s Kubernetes action tools", len(tools))
    if not tools:
        raise RuntimeError("No Kubernetes action tools were loaded from the action/admin MCP servers")

    return create_react_agent(
        model=get_llm(LLM_PROVIDER),
        tools=tools,
        prompt=ACTION_SYSTEM_PROMPT,
        checkpointer=action_checkpointer,
    )


async def invoke_action_agent(
    prompt: str,
    thread_id: str,
    user_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    agent_config = build_agent_config(thread_id, "action")
    logger.info("Action sub-agent configuration parameters: %s", agent_config)

    agent = await create_action_agent(user_context)
    return await agent.ainvoke(
        {
            "messages": [
                ("user", prompt),
            ]
        },
        config=agent_config,
    )


async def action_node(state: SupervisorState) -> SupervisorState:
    result = await invoke_action_agent(
        prompt=state["prompt"],
        thread_id=state["thread_id"],
        user_context=state.get("user_context", {}),
    )
    return {
        "result": result,
        "answer": result["messages"][-1].content,
    }
