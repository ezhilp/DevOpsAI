from __future__ import annotations

import os


OLLAMA = "ollama"
OPENAI = "openai"

LLM_PROVIDER = os.getenv("LLM_PROVIDER", OLLAMA).lower()
MODEL = os.getenv("MODEL", "gpt-4o-mini" if LLM_PROVIDER == OPENAI else "llama3.2:3b")
MODEL_URL = os.getenv(
    "MODEL_URL",
    "https://api.openai.com/v1" if LLM_PROVIDER == OPENAI else "http://localhost:11434",
)
KEEP_ALIVE = os.getenv("KEEP_ALIVE", "5m")
TEMPARATURE = float(os.getenv("TEMPARATURE", "0.1"))
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "30"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "1"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "800"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
