from __future__ import annotations

import asyncio
import os
from copy import deepcopy
from time import perf_counter
from typing import Any, Literal, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import create_react_agent

from app.config import ACTION_AGENT_V1, CONFIG, LLM_PROVIDER, REASONING_AGENT_V1
from app.logger import get_logger
from app.llm_factory import get_llm
from app.tools import get_action_tools, get_reasoning_tools


Route = Literal["reasoning", "action"]


class SupervisorState(TypedDict, total=False):
    prompt: str
    thread_id: str
    route: Route
    result: dict[str, Any]
    answer: str

logger = get_logger(__name__)

DEFAULT_THREAD_ID = os.getenv("AGENT_THREAD_ID", "local-devops-session-1")

SUPERVISOR_PROMPT = """
You are the supervisor for a Kubernetes operations assistant.

Classify the user's latest prompt into exactly one route:
- reasoning: inspect, read, troubleshoot, explain, summarize, get details, check status, list, diagnose, or collect cluster information.
- action: change cluster state, including scale, restart, rollout restart, delete, patch, update, modify, apply, create, drain, cordon, uncordon, or any request that asks to perform an operation.

Return only one lowercase word: reasoning or action.
"""

REASONING_SYSTEM_PROMPT = """
You are the Kubernetes reasoning sub-agent.

Use only read-only Kubernetes tools to collect details and explain current state.
Do not call action, admin, delete, patch, scale, restart, or mutation tools.
If the user asks for an action, say the supervisor should route that request to the action sub-agent.
Never invent Kubernetes fields. Use only values returned by tools.
"""

ACTION_SYSTEM_PROMPT = """
You are the Kubernetes action sub-agent.

Use Kubernetes action/admin tools only when the user explicitly asks to change cluster state.
Before calling a mutating tool, identify the target resource, namespace, and requested action from the user prompt.
Do not inspect unrelated resources unless the action requires resolving an ambiguous target.
After an action tool returns, summarize exactly what action was attempted and include the tool result.
"""

supervisor = None
supervisor_graph = None
reasoning_agent = None
action_agent = None

supervisor_lock = asyncio.Lock()
supervisor_graph_lock = asyncio.Lock()
reasoning_agent_lock = asyncio.Lock()
action_agent_lock = asyncio.Lock()

reasoning_checkpointer = MemorySaver()
action_checkpointer = MemorySaver()


def build_agent_config(thread_id: str, agent_name: str) -> dict[str, Any]:
    agent_config = deepcopy(CONFIG)
    agent_config["configurable"] = {
        "thread_id": f"{thread_id}:{agent_name}",
    }
    return agent_config


async def get_supervisor():
    global supervisor

    if supervisor is not None:
        return supervisor

    async with supervisor_lock:
        if supervisor is None:
            supervisor = get_llm(LLM_PROVIDER)
            logger.info("K8s supervisor initialized")
        return supervisor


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


async def get_action_agent():
    global action_agent

    if action_agent is not None:
        return action_agent

    async with action_agent_lock:
        if action_agent is not None:
            return action_agent

        tools = await get_action_tools()
        logger.info("Loaded %s Kubernetes action tools", len(tools))

        action_agent = create_react_agent(
            model=get_llm(LLM_PROVIDER),
            tools=tools,
            prompt=ACTION_SYSTEM_PROMPT,
            checkpointer=action_checkpointer,
        )
        logger.info("K8s action sub-agent initialized")
        return action_agent


def route_with_keywords(prompt: str) -> Route:
    normalized = prompt.lower()
    action_terms = (
        "scale",
        "restart",
        "rollout restart",
        "delete",
        "patch",
        "update",
        "modify",
        "apply",
        "create",
        "drain",
        "cordon",
        "uncordon",
        "set replicas",
        "increase replicas",
        "decrease replicas",
    )
    if any(term in normalized for term in action_terms):
        return "action"
    return "reasoning"


def parse_supervisor_route(content: str, prompt: str) -> Route:
    normalized = content.strip().lower()
    if "action" in normalized and "reasoning" not in normalized:
        return "action"
    if "reasoning" in normalized and "action" not in normalized:
        return "reasoning"
    return route_with_keywords(prompt)


async def route_prompt(prompt: str) -> Route:
    llm = await get_supervisor()
    response = await llm.ainvoke(
        [
            ("system", SUPERVISOR_PROMPT),
            ("user", prompt),
        ]
    )
    route = parse_supervisor_route(str(response.content), prompt)
    logger.info("Supervisor routed prompt to '%s'", route)
    return route


async def supervisor_node(state: SupervisorState) -> SupervisorState:
    route = await route_prompt(state["prompt"])
    return {"route": route}


def select_sub_agent(state: SupervisorState) -> Route:
    return state.get("route", "reasoning")


async def invoke_sub_agent(
    *,
    route: Route,
    prompt: str,
    thread_id: str,
) -> dict[str, Any]:
    agent_config = build_agent_config(thread_id, route)
    logger.info("Sub-agent configuration parameters: %s", agent_config)

    agent = await get_action_agent() if route == "action" else await get_reasoning_agent()
    result = await agent.ainvoke(
        {
            "messages": [
                ("user", prompt),
            ]
        },
        config=agent_config,
    )
    return result


async def reasoning_node(state: SupervisorState) -> SupervisorState:
    result = await invoke_sub_agent(
        route="reasoning",
        prompt=state["prompt"],
        thread_id=state["thread_id"],
    )
    return {
        "result": result,
        "answer": result["messages"][-1].content,
    }


async def action_node(state: SupervisorState) -> SupervisorState:
    result = await invoke_sub_agent(
        route="action",
        prompt=state["prompt"],
        thread_id=state["thread_id"],
    )
    return {
        "result": result,
        "answer": result["messages"][-1].content,
    }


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
