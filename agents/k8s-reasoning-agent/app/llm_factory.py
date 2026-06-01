import os
from app.logger import get_logger

from langchain_ollama import ChatOllama
from app.config import MODEL_URL, KEEP_ALIVE, MODEL, TEMPARATURE

logger = get_logger(__name__)

def get_llm(provider: str, model: str | None = None):
    if not model:
        model = MODEL

    llm = ChatOllama(
            model=model, 
            base_url=MODEL_URL,
            keep_alive=KEEP_ALIVE,
            temperature=TEMPARATURE)
    
    # if provider == "ollama":
    #     llm = ChatOllama(
    #         model=model, 
    #         base_url=MODEL_URL,
    #         keep_alive=KEEP_ALIVE,
    #         temperature=TEMPARATURE)
    
    logger.info("LLM initialized: provider=%s, model=%s, base_url=%s, keep_alive=%s, temperature=%s", provider, model, MODEL_URL, KEEP_ALIVE, TEMPARATURE)
    return llm