from langchain_ollama import ChatOllama

# PPROVIDERS
OLLAMA = "ollama"

# MODELS
QWEN_2_5_1_5B = "qwen2.5-coder:1.5b"
QWEN_2_5_3B = "qwen2.5-coder:3b"


def get_llm(provider: str, model: str | None = None):
    if not model:
        model = QWEN_2_5_1_5B

    llm = ChatOllama(
            model=model, 
            base_url="http://localhost:11434",
            temperature=0)
    
    if provider == "ollama":
        llm = ChatOllama(
            model=model, 
            base_url="http://localhost:11434",
            temperature=0)
    
    return llm