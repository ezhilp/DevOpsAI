from app.config.logger import get_logger

from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from app.config import (
    KEEP_ALIVE,
    LLM_MAX_RETRIES,
    LLM_MAX_TOKENS,
    LLM_TIMEOUT,
    MODEL,
    MODEL_URL,
    OLLAMA,
    OPENAI,
    OPENAI_API_KEY,
    TEMPARATURE,
)

logger = get_logger(__name__)


def get_llm(provider: str, model: str | None = None):
    provider = provider.lower()

    if provider == OLLAMA:
        model = model or MODEL
        llm = ChatOllama(
            model=model,
            base_url=MODEL_URL,
            keep_alive=KEEP_ALIVE,
            temperature=TEMPARATURE,
        )
        logger.info(
            "LLM initialized: provider=%s, model=%s, base_url=%s, keep_alive=%s, temperature=%s",
            provider,
            model,
            MODEL_URL,
            KEEP_ALIVE,
            TEMPARATURE,
        )
        return llm

    if provider == OPENAI:
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY must be set when LLM_PROVIDER=openai")

        model = model or MODEL
        llm = ChatOpenAI(
            model=model,
            api_key=OPENAI_API_KEY,
            base_url=MODEL_URL,
            temperature=TEMPARATURE,
            timeout=LLM_TIMEOUT,
            max_retries=LLM_MAX_RETRIES,
            max_tokens=LLM_MAX_TOKENS,
        )
        logger.info(
            "LLM initialized: provider=%s, model=%s, base_url=%s, temperature=%s, timeout=%s, max_retries=%s, max_tokens=%s",
            provider,
            model,
            MODEL_URL,
            TEMPARATURE,
            LLM_TIMEOUT,
            LLM_MAX_RETRIES,
            LLM_MAX_TOKENS,
        )
        return llm

    supported_providers = ", ".join([OLLAMA, OPENAI])
    raise ValueError(f"Unsupported LLM provider '{provider}'. Supported providers: {supported_providers}")
