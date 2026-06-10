from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE)


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.replace("\\n", "\n")


def _env_bool(name: str, default: bool) -> bool:
    value = _env(name)
    if not value:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


APP_NAME = _env("AGENT_GATEWAY_APP_NAME", "devopsai-agent-gateway")
LOG_LEVEL = _env("LOG_LEVEL", "INFO")
PROCESS_TOOL_CONTEXT = _env_bool("PROCESS_TOOL_CONTEXT", True)

DEVOPSAI_TOOL_JWT_SIGNING_KEY = _env("DEVOPSAI_TOOL_JWT_SIGNING_KEY")

OPA_URL = _env("OPA_URL", "http://opa:8181/v1/data/devopsai/agent_gateway/allow")
OPA_TIMEOUT_SECONDS = float(_env("OPA_TIMEOUT_SECONDS", "5"))

TOOL_REQUEST_TIMEOUT_SECONDS = float(_env("TOOL_REQUEST_TIMEOUT_SECONDS", "30"))
MCP_K8S_READ_URL = _env("MCP_K8S_READ_URL", "http://k8s-read:8000/mcp")
MCP_K8S_ACTION_URL = _env("MCP_K8S_ACTION_URL", "http://k8s-action:8000/mcp")
MCP_K8S_ADMIN_URL = _env("MCP_K8S_ADMIN_URL", "http://k8s-admin:8000/mcp")

MCP_K8S_READ_TOOL_NAME_PREFIX = _env("MCP_K8S_READ_TOOL_NAME_PREFIX")
MCP_K8S_ACTION_TOOL_NAME_PREFIX = _env("MCP_K8S_ACTION_TOOL_NAME_PREFIX")
MCP_K8S_ADMIN_TOOL_NAME_PREFIX = _env("MCP_K8S_ADMIN_TOOL_NAME_PREFIX")
