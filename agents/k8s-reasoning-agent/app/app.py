from langchain_ollama import ChatOllama
from langgraph.prebuilt import create_react_agent
from langchain_core.tools import tool
from app.llm_factory import get_llm, OLLAMA

@tool
def get_pod_status(namespace: str, pod_name: str) -> str:
    """
    Ask the data collection agent for Kubernetes pod status.
    """
    return f"{namespace}/{pod_name} restart_count=3, status=Running"

agent = create_react_agent(
    model=get_llm(OLLAMA),
    tools=[get_pod_status]
)

result = agent.invoke({
    "messages": [
        ("user", "Check pod api-server in dev namespace")
    ]
})

print(result["messages"][-1].content)