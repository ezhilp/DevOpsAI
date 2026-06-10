from __future__ import annotations

from typing import Any

import httpx
from fastapi import HTTPException, status

from app.config import OPA_TIMEOUT_SECONDS, OPA_URL
from app.logger import get_logger
from app.models import AuthorizationDecision, TokenContext
from app.tool_registry import ToolDefinition


logger = get_logger(__name__)


def _parse_decision(payload: dict[str, Any]) -> AuthorizationDecision:
    logger.info("Entering _parse_decision")
    result = payload.get("result")
    if isinstance(result, bool):
        decision = AuthorizationDecision(allowed=result)
        logger.info("Exiting _parse_decision")
        return decision
    if isinstance(result, dict):
        allowed = bool(result.get("allow", result.get("allowed", False)))
        reason = result.get("reason")
        decision = AuthorizationDecision(allowed=allowed, reason=str(reason) if reason else None)
        logger.info("Exiting _parse_decision")
        return decision
    logger.error("OPA response did not include a decision")
    decision = AuthorizationDecision(allowed=False, reason="OPA response did not include a decision")
    logger.info("Exiting _parse_decision")
    return decision


async def authorize_tool_call(
    *,
    token_context: TokenContext,
    tool: ToolDefinition,
    parameters: dict[str, Any],
) -> AuthorizationDecision:
    logger.info(
        "Entering authorize_tool_call for tool='%s' user='%s' agent_id='%s'",
        tool.name,
        token_context.email,
        token_context.agent_id,
    )
    opa_input = {
        "user": {
            "sub": token_context.sub,
            "email": token_context.email,
            "groups": token_context.groups,
            "name": token_context.name,
            "role": token_context.role,
        },
        "agent_id": token_context.agent_id,
        "tool": {
            "name": tool.name,
            "service": tool.service_name,
            "action": tool.action,
            "destructive": tool.destructive,
        },
        "parameters": parameters,
    }

    try:
        async with httpx.AsyncClient(timeout=OPA_TIMEOUT_SECONDS) as client:
            response = await client.post(OPA_URL, json={"input": opa_input})
            response.raise_for_status()
    except httpx.HTTPError as exc:
        logger.exception("OPA authorization request failed for tool '%s'", tool.name)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"OPA authorization request failed: {exc}",
        ) from exc

    decision = _parse_decision(response.json())
    if not decision.allowed:
        logger.error(
            "OPA denied tool '%s': %s",
            tool.name,
            decision.reason or "no reason provided",
        )
    logger.info("Exiting authorize_tool_call for tool='%s'", tool.name)
    return decision
