from __future__ import annotations

import asyncio
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from app.agents.agent_config import build_agent_config
from app.config import LLM_PROVIDER, REASONING_SYSTEM_PROMPT
from app.llm_factory import get_llm
from app.logger import get_logger
from app.agents.state import SupervisorState
from app.tools import get_reasoning_tools


logger = get_logger(__name__)

reasoning_agent = None
reasoning_agent_lock = asyncio.Lock()
reasoning_checkpointer = MemorySaver()


async def get_reasoning_agent():
    global reasoning_agent

    if reasoning_agent is not None:
        return reasoning_agent

    async with reasoning_agent_lock:
        if reasoning_agent is not None:
            return reasoning_agent

        tools = await get_reasoning_tools()
        logger.info("Loaded %s Kubernetes reasoning tools", len(tools))

        reasoning_agent = create_react_agent(
            model=get_llm(LLM_PROVIDER),
            tools=tools,
            prompt=REASONING_SYSTEM_PROMPT,
            checkpointer=reasoning_checkpointer,
        )
        logger.info("K8s reasoning sub-agent initialized")
        return reasoning_agent


async def invoke_reasoning_agent(prompt: str, thread_id: str) -> dict[str, Any]:
    agent_config = build_agent_config(thread_id, "reasoning")
    logger.info("Reasoning sub-agent configuration parameters: %s", agent_config)

    agent = await get_reasoning_agent()
    return await agent.ainvoke(
        {
            "messages": [
                ("user", prompt),
            ]
        },
        config=agent_config,
    )


async def reasoning_node(state: SupervisorState) -> SupervisorState:
    result = await invoke_reasoning_agent(
        prompt=state["prompt"],
        thread_id=state["thread_id"],
    )
    return {
        "result": result,
        "answer": result["messages"][-1].content,
    }
