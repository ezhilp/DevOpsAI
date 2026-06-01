from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.config import MCP_K8S_READ_URL, REASONING_AGENT_V1
from app.logger import get_logger


logger = get_logger(__name__)


def get_tool_url(agent_id: str | None = None) -> str:
    if agent_id == REASONING_AGENT_V1:
        return MCP_K8S_READ_URL

    return MCP_K8S_READ_URL


async def get_tools(agent_id: str | None = None) -> list[BaseTool]:
    logger.info("Loading MCP tools for agent_id='%s'", agent_id)
    mcp_client = MultiServerMCPClient(
        {
            "k8s_read": {
                "transport": "streamable_http",
                "url": get_tool_url(agent_id),
            }
        }
    )

    return await mcp_client.get_tools()
