from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.config import (
    ACTION_AGENT_V1,
    MCP_K8S_ACTION_URL,
    MCP_K8S_ADMIN_URL,
    MCP_K8S_READ_URL,
    REASONING_AGENT_V1,
    get_agent_mcp_bearer_token,
)
from app.logger import get_logger


logger = get_logger(__name__)


def get_tool_url(agent_id: str | None = None) -> str:
    if agent_id == REASONING_AGENT_V1:
        return MCP_K8S_READ_URL
    if agent_id == ACTION_AGENT_V1:
        return MCP_K8S_ACTION_URL

    return MCP_K8S_READ_URL


def get_mcp_headers(agent_id: str) -> dict[str, str] | None:
    token = get_agent_mcp_bearer_token(agent_id)
    if not token:
        return None
    return {
        "Authorization": f"Bearer {token}",
    }


async def get_reasoning_tools() -> list[BaseTool]:
    logger.info("Loading Kubernetes read MCP tools from '%s'", MCP_K8S_READ_URL)
    mcp_client = MultiServerMCPClient(
        {
            "k8s_read": {
                "transport": "streamable_http",
                "url": MCP_K8S_READ_URL,
                "headers": get_mcp_headers(REASONING_AGENT_V1),
            }
        }
    )

    return await mcp_client.get_tools()


async def get_action_tools() -> list[BaseTool]:
    logger.info(
        "Loading Kubernetes action/admin MCP tools from action='%s' admin='%s'",
        MCP_K8S_ACTION_URL,
        MCP_K8S_ADMIN_URL,
    )
    mcp_client = MultiServerMCPClient(
        {
            "k8s_action": {
                "transport": "streamable_http",
                "url": MCP_K8S_ACTION_URL,
                "headers": get_mcp_headers(ACTION_AGENT_V1),
            },
            "k8s_admin": {
                "transport": "streamable_http",
                "url": MCP_K8S_ADMIN_URL,
                "headers": get_mcp_headers(ACTION_AGENT_V1),
            }
        }
    )

    return await mcp_client.get_tools()


async def get_tools(agent_id: str | None = None) -> list[BaseTool]:
    if agent_id == ACTION_AGENT_V1:
        return await get_action_tools()

    return await get_reasoning_tools()
