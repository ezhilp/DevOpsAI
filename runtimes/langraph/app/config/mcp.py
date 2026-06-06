from __future__ import annotations

import os


MCP_K8S_READ_URL = os.getenv("MCP_K8S_READ_URL", "http://localhost:8080/mcp")
MCP_K8S_ACTION_URL = os.getenv("MCP_K8S_ACTION_URL", "http://localhost:8001/mcp")
MCP_K8S_ADMIN_URL = os.getenv("MCP_K8S_ADMIN_URL", "http://localhost:8002/mcp")
DEVOPSAI_TOOL_JWT_SIGNING_KEY = os.getenv("DEVOPSAI_TOOL_JWT_SIGNING_KEY", "")
DEVOPSAI_TOOL_JWT_TTL_SECONDS = int(os.getenv("DEVOPSAI_TOOL_JWT_TTL_SECONDS", "300"))

REASONING_AGENT_V1 = "REASONING_AGENT_V1"
ACTION_AGENT_V1 = "ACTION_AGENT_V1"

AGENT_MCP_TOKEN_ENV = {
    REASONING_AGENT_V1: "REASONING_AGENT_MCP_BEARER_TOKEN",
    ACTION_AGENT_V1: "ACTION_AGENT_MCP_BEARER_TOKEN",
}


def get_agent_mcp_bearer_token(agent_id: str) -> str:
    token_env_var = AGENT_MCP_TOKEN_ENV.get(agent_id)
    if not token_env_var:
        return ""
    return os.getenv(token_env_var, "")
