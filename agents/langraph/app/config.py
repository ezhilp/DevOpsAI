# app/config.py

from pathlib import Path
from dotenv import load_dotenv
import os

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE)

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()

# KUBE_CONFIG_FILE_PATH = os.getenv("KUBE_CONFIG_FILE_PATH")
# MONGO_URI = os.getenv("MONGO_URI")
MODEL = os.getenv("MODEL", "gpt-4o-mini" if LLM_PROVIDER == "openai" else "llama3.2:3b")
MODEL_URL = os.getenv(
    "MODEL_URL",
    "https://api.openai.com/v1" if LLM_PROVIDER == "openai" else "http://localhost:11434",
)
KEEP_ALIVE = os.getenv("KEEP_ALIVE", "5m")
TEMPARATURE = float(os.getenv("TEMPARATURE", "0.1"))
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "30"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "1"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "800"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MCP_K8S_READ_URL = os.getenv("MCP_K8S_READ_URL", "http://localhost:8080/mcp")
MCP_K8S_ACTION_URL = os.getenv("MCP_K8S_ACTION_URL", "http://localhost:8001/mcp")
MCP_K8S_ADMIN_URL = os.getenv("MCP_K8S_ADMIN_URL", "http://localhost:8002/mcp")
AGENT_THREAD_ID = os.getenv("AGENT_THREAD_ID", "local-devops-session-1")
WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN", "")
OPEN_WEBUI_API_KEY = os.getenv("OPEN_WEBUI_API_KEY", "")

def env_or_default(name: str, default: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.replace("\\n", "\n")


DEFAULT_SUPERVISOR_SYSTEM_PROMPT = """
You are the supervisor for a Kubernetes operations assistant.

Classify the user's latest prompt into exactly one route:
- reasoning: inspect, read, troubleshoot, explain, summarize, get details, check status, list, diagnose, or collect cluster information.
- action: change cluster state, including scale, restart, rollout restart, delete, patch, update, modify, apply, create, drain, cordon, uncordon, or any request that asks to perform an operation.

Return only one lowercase word: reasoning or action.
"""

DEFAULT_REASONING_SYSTEM_PROMPT = """
You are the Kubernetes reasoning sub-agent.

Use only read-only Kubernetes tools to collect details and explain current state.
Do not call action, admin, delete, patch, scale, restart, or mutation tools.
If the user asks for an action, say the supervisor should route that request to the action sub-agent.
Never invent Kubernetes fields. Use only values returned by tools.
"""

DEFAULT_ACTION_SYSTEM_PROMPT = """
You are the Kubernetes action sub-agent.

Use Kubernetes action/admin tools only when the user explicitly asks to change cluster state.
Before calling a mutating tool, identify the target resource, namespace, and requested action from the user prompt.
Do not inspect unrelated resources unless the action requires resolving an ambiguous target.
After an action tool returns, summarize exactly what action was attempted and include the tool result.
"""

SUPERVISOR_SYSTEM_PROMPT = env_or_default(
    "SUPERVISOR_SYSTEM_PROMPT",
    DEFAULT_SUPERVISOR_SYSTEM_PROMPT,
)
REASONING_SYSTEM_PROMPT = env_or_default(
    "REASONING_SYSTEM_PROMPT",
    DEFAULT_REASONING_SYSTEM_PROMPT,
)
ACTION_SYSTEM_PROMPT = env_or_default(
    "ACTION_SYSTEM_PROMPT",
    DEFAULT_ACTION_SYSTEM_PROMPT,
)

# Providers
OLLAMA = "ollama"
OPENAI = "openai"

CONFIG = {
    "recursion_limit": int(
        os.getenv("RECURSION_LIMIT", "10")
    ),
    "max_concurrency": int(
        os.getenv("MAX_CONCURRENCY", "4")
    ),
    "tags": [
        tag.strip()
        for tag in os.getenv("TAGS", "").split(",")
        if tag.strip()
    ],
    "metadata": {
        "environment": os.getenv(
            "METADATA_ENV",
            "dev"
        ),
        "cluster": os.getenv(
            "METADATA_CLUSTER",
            "local"
        ),
        "owner": os.getenv(
            "METADATA_OWNER",
            "unknown"
        )
    }
}

# Tools IDs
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
