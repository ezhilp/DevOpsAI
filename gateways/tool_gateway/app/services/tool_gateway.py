from __future__ import annotations

import json
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from fastapi import HTTPException, status

from app.config import TOOL_REQUEST_TIMEOUT_SECONDS
from app.logger import get_logger
from app.models import TokenContext
from app.services.opa import authorize_tool_call
from app.tool_registry import ToolDefinition, get_tool_registry


logger = get_logger(__name__)


class DownstreamToolNotFoundError(Exception):
    """Raised when the configured MCP endpoint does not expose a registered tool."""


def resolve_tool(tool_name: str) -> ToolDefinition:
    logger.info("Entering resolve_tool for tool='%s'", tool_name)
    registry = get_tool_registry()
    tool = registry.get(tool_name)
    if not tool:
        logger.error("Unsupported tool '%s'", tool_name)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unsupported tool '{tool_name}'",
        )
    logger.info("Exiting resolve_tool for tool='%s'", tool_name)
    return tool


async def _resolve_downstream_tool_name(
    session: ClientSession,
    tool: ToolDefinition,
) -> str:
    logger.info(
        "Entering _resolve_downstream_tool_name for tool='%s' service='%s'",
        tool.name,
        tool.service_name,
    )
    downstream_tool_name = f"{tool.name_prefix}{tool.name}"
    tools_result = await session.list_tools()
    available_tools = sorted(item.name for item in tools_result.tools)
    if downstream_tool_name in available_tools:
        logger.info(
            "Exiting _resolve_downstream_tool_name with downstream_tool='%s'",
            downstream_tool_name,
        )
        return downstream_tool_name

    available = ", ".join(available_tools) if available_tools else "none"
    logger.error(
        "Downstream tool '%s' not found in service='%s'. Available tools: %s",
        downstream_tool_name,
        tool.service_name,
        available,
    )
    raise DownstreamToolNotFoundError(
        f"MCP service '{tool.service_name}' at '{tool.base_url}' does not expose "
        f"tool '{downstream_tool_name}'. Available tools: {available}"
    )


async def invoke_tool_service(
    *,
    tool: ToolDefinition,
    parameters: dict[str, Any],
    authorization_header: str | None = None,
) -> dict[str, Any]:
    logger.info(
        "Entering invoke_tool_service for tool='%s' service='%s'",
        tool.name,
        tool.service_name,
    )
    headers = {"Authorization": authorization_header} if authorization_header else None
    try:
        async with streamablehttp_client(
            tool.base_url,
            headers=headers,
            timeout=TOOL_REQUEST_TIMEOUT_SECONDS,
        ) as (read_stream, write_stream, _get_session_id):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                downstream_tool_name = await _resolve_downstream_tool_name(session, tool)
                result = await session.call_tool(downstream_tool_name, parameters)
    except DownstreamToolNotFoundError as exc:
        logger.error("MCP tool service configuration mismatch: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("MCP tool service request failed for '%s'", tool.name)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"MCP tool service request failed: {exc}",
        ) from exc

    if result.isError:
        logger.error("MCP tool service returned an error for '%s'", tool.name)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"MCP tool service returned an error for '{tool.name}'",
        )

    if isinstance(result.structuredContent, dict):
        logger.info("Exiting invoke_tool_service for tool='%s'", tool.name)
        return result.structuredContent

    text_parts = [
        content.text
        for content in result.content
        if getattr(content, "type", None) == "text" and getattr(content, "text", None)
    ]
    if len(text_parts) == 1:
        try:
            payload = json.loads(text_parts[0])
            if isinstance(payload, dict):
                logger.info("Exiting invoke_tool_service for tool='%s'", tool.name)
                return payload
            logger.info("Exiting invoke_tool_service for tool='%s'", tool.name)
            return {"result": payload}
        except json.JSONDecodeError:
            logger.info("Exiting invoke_tool_service for tool='%s'", tool.name)
            return {"result": text_parts[0]}

    logger.info("Exiting invoke_tool_service for tool='%s'", tool.name)
    return {"content": text_parts}


async def invoke_tool(
    *,
    tool_name: str,
    parameters: dict[str, Any],
    authorization_header: str | None = None,
) -> dict[str, Any]:
    logger.info("Entering invoke_tool for tool='%s'", tool_name)
    tool = resolve_tool(tool_name)
    result = await invoke_tool_service(
        tool=tool,
        parameters=parameters,
        authorization_header=authorization_header,
    )
    logger.info("Exiting invoke_tool for tool='%s'", tool_name)
    return result


async def authorize_and_invoke_tool(
    *,
    tool_name: str,
    parameters: dict[str, Any],
    token_context: TokenContext,
    authorization_header: str,
) -> dict[str, Any]:
    logger.info(
        "Entering authorize_and_invoke_tool for tool='%s' user='%s'",
        tool_name,
        token_context.email,
    )
    tool = resolve_tool(tool_name)
    decision = await authorize_tool_call(
        token_context=token_context,
        tool=tool,
        parameters=parameters,
    )
    if not decision.allowed:
        logger.error(
            "Authorization denied for tool='%s': %s",
            tool.name,
            decision.reason or "Tool call is not authorized",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=decision.reason or "Tool call is not authorized",
        )

    result = await invoke_tool(
        tool_name=tool.name,
        parameters=parameters,
        authorization_header=authorization_header,
    )
    logger.info("Exiting authorize_and_invoke_tool for tool='%s'", tool_name)
    return result
