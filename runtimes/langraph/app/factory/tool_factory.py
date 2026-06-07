from __future__ import annotations

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.config.logger import get_logger


logger = get_logger(__name__)


def create_mcp_tools_client(
    server_name: str,
    *,
    url: str,
    headers: dict[str, str] | None = None,
) -> MultiServerMCPClient:
    logger.info("Creating MCP tools client '%s' for url='%s'", server_name, url)
    return MultiServerMCPClient(
        {
            server_name: {
                "transport": "streamable_http",
                "url": url,
                "headers": headers,
            }
        }
    )


async def load_mcp_tools(
    servers: dict[str, dict[str, object]],
) -> list[BaseTool]:
    logger.info("Loading MCP tools from servers: %s", ", ".join(servers.keys()))
    mcp_client = MultiServerMCPClient(servers)
    return await mcp_client.get_tools()
