from __future__ import annotations

import asyncio
import os
from copy import deepcopy
from time import perf_counter
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from app.config import CONFIG, OLLAMA, REASONING_AGENT_V1
from app.logger import get_logger
from app.llm_factory import get_llm
from app.tools import get_tools


logger = get_logger(__name__)

DEFAULT_THREAD_ID = os.getenv("AGENT_THREAD_ID", "local-devops-session-1")

SYSTEM_PROMPT = """
You are a Kubernetes troubleshooting assistant.

Rules:
1. Call tools only when necessary.
2. Never call the same tool twice with identical arguments.
3. After receiving tool output, provide a final answer.
4. If sufficient information is available, stop calling tools.
"""

checkpointer = MemorySaver()
agent = None
agent_lock = asyncio.Lock()


async def get_agent():
    global agent

    if agent is not None:
        return agent

    async with agent_lock:
        if agent is not None:
            return agent

        tools = await get_tools(REASONING_AGENT_V1)
        logger.info("Loaded %s MCP tools", len(tools))

        agent = create_react_agent(
            model=get_llm(OLLAMA),
            tools=tools,
            prompt=SYSTEM_PROMPT,
            checkpointer=checkpointer,
        )
        logger.info("K8s reasoning agent initialized")
        return agent


async def call_agent(
    prompt: str,
    *,
    thread_id: str = DEFAULT_THREAD_ID,
) -> dict[str, Any]:
    agent_config = deepcopy(CONFIG)
    agent_config["configurable"] = {
        "thread_id": thread_id
    }
    logger.info("Agent configuration parameters: %s", agent_config)

    reasoning_agent = await get_agent()

    start = perf_counter()
    result = await reasoning_agent.ainvoke(
        {
            "messages": [
                ("user", prompt)
            ]
        },
        config=agent_config,
    )
    end = perf_counter()

    logger.info("Agent prompt completed")
    return {
        "answer": result["messages"][-1].content,
        "elapsed_seconds": round(end - start, 2),
        "thread_id": thread_id,
    }


if __name__ == "__main__":
    smoke_prompt = "Get details of node k3d-devops-ai-agent-0 in cluster local"
    response = asyncio.run(call_agent(smoke_prompt))
    print(f"Total time: {response['elapsed_seconds']:.2f} seconds")
    print(response["answer"])
