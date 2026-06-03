from __future__ import annotations

import asyncio
from time import perf_counter
from typing import Any

from app.config import AGENT_THREAD_ID
from app.graph import get_supervisor_graph
from app.logger import get_logger


logger = get_logger(__name__)

DEFAULT_THREAD_ID = AGENT_THREAD_ID


async def call_agent(
    prompt: str,
    *,
    thread_id: str = DEFAULT_THREAD_ID,
) -> dict[str, Any]:
    start = perf_counter()
    graph = await get_supervisor_graph()
    result = await graph.ainvoke(
        {
            "prompt": prompt,
            "thread_id": thread_id,
        },
    )
    end = perf_counter()

    route = result["route"]
    logger.info("Agent prompt completed through route '%s'", route)
    return {
        "answer": result["answer"],
        "elapsed_seconds": round(end - start, 2),
        "thread_id": thread_id,
        "route": route,
    }


if __name__ == "__main__":
    smoke_prompt = "Get details of node k3d-devops-ai-agent-0 in cluster local"
    response = asyncio.run(call_agent(smoke_prompt))
    print(f"Route: {response['route']}")
    print(f"Total time: {response['elapsed_seconds']:.2f} seconds")
    print(response["answer"])
