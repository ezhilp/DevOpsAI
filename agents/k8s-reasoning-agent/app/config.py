# app/config.py

from pathlib import Path
from dotenv import load_dotenv
import os

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE)

# KUBE_CONFIG_FILE_PATH = os.getenv("KUBE_CONFIG_FILE_PATH")
# MONGO_URI = os.getenv("MONGO_URI")
MODEL = os.getenv("MODEL", "llama3.2:3b")
MODEL_URL = os.getenv("MODEL_URL", "http://localhost:11434")
KEEP_ALIVE = os.getenv("KEEP_ALIVE", "5m")
TEMPARATURE = float(os.getenv("TEMPARATURE", "0.1"))
MCP_K8S_READ_URL = os.getenv("MCP_K8S_READ_URL", "http://localhost:8080/mcp")
MCP_K8S_ACTION_URL = os.getenv("MCP_K8S_ACTION_URL", "http://localhost:8001/mcp")
MCP_K8S_ADMIN_URL = os.getenv("MCP_K8S_ADMIN_URL", "http://localhost:8002/mcp")

# PPROVIDERS
OLLAMA = "ollama"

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
