from __future__ import annotations

import asyncio

from app.config import LLM_PROVIDER, SUPERVISOR_SYSTEM_PROMPT
from app.llm_factory import get_llm
from app.logger import get_logger
from app.agents.state import Route, SupervisorState


logger = get_logger(__name__)

supervisor = None
supervisor_lock = asyncio.Lock()


async def get_supervisor():
    global supervisor

    if supervisor is not None:
        return supervisor

    async with supervisor_lock:
        if supervisor is None:
            supervisor = get_llm(LLM_PROVIDER)
            logger.info("K8s supervisor initialized")
        return supervisor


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
            ("system", SUPERVISOR_SYSTEM_PROMPT),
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
