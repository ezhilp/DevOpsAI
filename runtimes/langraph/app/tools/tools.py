from langchain_core.tools import BaseTool

from app.config import (
    ACTION_AGENT_V1,
    MCP_K8S_ACTION_URL,
    MCP_K8S_ADMIN_URL,
    MCP_K8S_READ_URL,
    REASONING_AGENT_V1,
)
from app.auth import create_tool_auth_jwt
from app.config.logger import get_logger
from app.factory.tool_factory import load_mcp_tools


logger = get_logger(__name__)


def get_tool_url(agent_id: str | None = None) -> str:
    if agent_id == REASONING_AGENT_V1:
        return MCP_K8S_READ_URL
    if agent_id == ACTION_AGENT_V1:
        return MCP_K8S_ACTION_URL

    return MCP_K8S_READ_URL


def get_mcp_headers(
    agent_id: str,
    user_context: dict[str, object] | None = None,
) -> dict[str, str] | None:
    token = create_tool_auth_jwt(
        agent_id=agent_id,
        user_context=user_context,
    )
    return {
        "Authorization": f"Bearer {token}",
    }


async def get_reasoning_tools(
    user_context: dict[str, object] | None = None,
) -> list[BaseTool]:
    logger.info("Loading Kubernetes read MCP tools from '%s'", MCP_K8S_READ_URL)
    return await load_mcp_tools(
        {
            "k8s_read": {
                "transport": "streamable_http",
                "url": MCP_K8S_READ_URL,
                "headers": get_mcp_headers(REASONING_AGENT_V1, user_context),
            }
        }
    )


async def get_action_tools(
    user_context: dict[str, object] | None = None,
) -> list[BaseTool]:
    logger.info(
        "Loading Kubernetes action/admin MCP tools from action='%s' admin='%s'",
        MCP_K8S_ACTION_URL,
        MCP_K8S_ADMIN_URL,
    )
    return await load_mcp_tools(
        {
            "k8s_action": {
                "transport": "streamable_http",
                "url": MCP_K8S_ACTION_URL,
                "headers": get_mcp_headers(ACTION_AGENT_V1, user_context),
            },
            "k8s_admin": {
                "transport": "streamable_http",
                "url": MCP_K8S_ADMIN_URL,
                "headers": get_mcp_headers(ACTION_AGENT_V1, user_context),
            }
        }
    )


async def get_tools(
    agent_id: str | None = None,
    user_context: dict[str, object] | None = None,
) -> list[BaseTool]:
    if agent_id == ACTION_AGENT_V1:
        return await get_action_tools(user_context)

    return await get_reasoning_tools(user_context)
