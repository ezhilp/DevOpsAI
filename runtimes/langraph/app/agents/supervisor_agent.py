from __future__ import annotations

import asyncio

from app.agents.state import Route, SupervisorState
from app.config import LLM_PROVIDER, SUPERVISOR_SYSTEM_PROMPT
from app.config.logger import get_logger
from app.factory.llm_factory import get_llm


logger = get_logger(__name__)

supervisor = None
supervisor_lock = asyncio.Lock()

ACTION_TERMS = (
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

READ_TERMS = (
    "get",
    "describe",
    "details",
    "detail",
    "show",
    "inspect",
    "check",
    "status",
    "list",
    "diagnose",
    "troubleshoot",
    "summarize",
    "explain",
)

KUBERNETES_RESOURCE_TERMS = (
    "pod",
    "pods",
    "deployment",
    "deployments",
    "service",
    "services",
    "node",
    "nodes",
    "namespace",
    "namespaces",
    "cluster",
    "configmap",
    "configmaps",
    "secret",
    "secrets",
    "ingress",
    "ingresses",
    "job",
    "jobs",
    "cronjob",
    "cronjobs",
    "statefulset",
    "statefulsets",
    "daemonset",
    "daemonsets",
    "replicaset",
    "replicasets",
)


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
    if any(term in normalized for term in ACTION_TERMS):
        return "action"
    return "reasoning"


def is_obvious_read_request(prompt: str) -> bool:
    normalized = prompt.lower()
    has_read_term = any(term in normalized for term in READ_TERMS)
    has_resource_term = any(term in normalized for term in KUBERNETES_RESOURCE_TERMS)
    return has_read_term and has_resource_term


def parse_supervisor_route(content: str, prompt: str) -> Route:
    normalized = content.strip().lower()
    if "action" in normalized and "reasoning" not in normalized:
        return "action"
    if "reasoning" in normalized and "action" not in normalized:
        return "reasoning"
    return route_with_keywords(prompt)


async def route_prompt(prompt: str) -> Route:
    keyword_route = route_with_keywords(prompt)
    if keyword_route == "action":
        logger.info("Supervisor routed prompt to 'action' with deterministic keyword match")
        return "action"
    if is_obvious_read_request(prompt):
        logger.info("Supervisor routed prompt to 'reasoning' with deterministic read match")
        return "reasoning"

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
