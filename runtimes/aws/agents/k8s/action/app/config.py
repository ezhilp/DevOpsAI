from __future__ import annotations

import os


def env_or_default(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.replace("\\n", "\n")


AGENTCORE_AGENT_ID = env_or_default("AGENTCORE_AGENT_ID")
AGENTCORE_AGENT_ALIAS_ID = env_or_default("AGENTCORE_AGENT_ALIAS_ID")
AGENT_NAME = env_or_default("AGENT_NAME", "k8s-action-agent")
AGENT_URL = env_or_default("AGENT_URL", "http://localhost:9000/invocations")
PORT = int(env_or_default("PORT", "8080"))
LOG_LEVEL = env_or_default("LOG_LEVEL", "INFO")
DEFAULT_NAMESPACE = env_or_default("DEFAULT_NAMESPACE", "default")
ENVIRONMENT = env_or_default("ENVIRONMENT", "local")
LLM_PROVIDER = env_or_default("LLM_PROVIDER", "bedrock")
AWS_REGION = env_or_default("AWS_REGION", "us-east-1")
BEDROCK_MODEL_ID = env_or_default("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0")

MCP_SERVER_NAME = env_or_default("MCP_SERVER_NAME", "k8s_action")
MCP_SERVER_URL = env_or_default("MCP_SERVER_URL", "http://mcp-k8s-action:8000/mcp")
