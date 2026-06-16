from __future__ import annotations

import os


def env_or_default(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.replace("\\n", "\n")


DEFAULT_NAMESPACE = env_or_default("DEFAULT_NAMESPACE", "default")
LOG_LEVEL = env_or_default("LOG_LEVEL", "INFO")
