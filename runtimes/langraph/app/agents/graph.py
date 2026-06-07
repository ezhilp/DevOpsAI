from __future__ import annotations

import asyncio

from langgraph.graph import END, StateGraph

from app.agents.action_agent import action_node
from app.agents.reasoning_agent import reasoning_node
from app.agents.state import SupervisorState
from app.agents.supervisor_agent import select_sub_agent, supervisor_node
from app.config.logger import get_logger


logger = get_logger(__name__)

supervisor_graph = None
supervisor_graph_lock = asyncio.Lock()


async def get_supervisor_graph():
    global supervisor_graph

    if supervisor_graph is not None:
        return supervisor_graph

    async with supervisor_graph_lock:
        if supervisor_graph is not None:
            return supervisor_graph

        workflow = StateGraph(SupervisorState)
        workflow.add_node("supervisor", supervisor_node)
        workflow.add_node("reasoning", reasoning_node)
        workflow.add_node("action", action_node)
        workflow.set_entry_point("supervisor")
        workflow.add_conditional_edges(
            "supervisor",
            select_sub_agent,
            {
                "reasoning": "reasoning",
                "action": "action",
            },
        )
        workflow.add_edge("reasoning", END)
        workflow.add_edge("action", END)

        supervisor_graph = workflow.compile()
        logger.info("K8s supervisor graph initialized")
        return supervisor_graph
