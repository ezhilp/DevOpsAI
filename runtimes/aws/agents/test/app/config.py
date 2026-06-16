from __future__ import annotations

import os


def env_or_default(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value


AGENTCORE_AGENT_ID = env_or_default("AGENTCORE_AGENT_ID")
AGENTCORE_AGENT_ALIAS_ID = env_or_default("AGENTCORE_AGENT_ALIAS_ID")
AGENT_NAME = env_or_default("AGENT_NAME", "k8s-read-agent")
PORT = int(env_or_default("PORT", "8080"))
LOG_LEVEL = env_or_default("LOG_LEVEL", "INFO")
DEFAULT_NAMESPACE = env_or_default("DEFAULT_NAMESPACE", "default")
ENVIRONMENT = env_or_default("ENVIRONMENT", "local")
LLM_PROVIDER = env_or_default("LLM_PROVIDER", "ollama" if ENVIRONMENT == "local" else "bedrock")
OLLAMA_BASE_URL = env_or_default("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = env_or_default("OLLAMA_MODEL", "llama3.1")
AWS_REGION = env_or_default("AWS_REGION", "us-east-1")
BEDROCK_MODEL_ID = env_or_default("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0")
