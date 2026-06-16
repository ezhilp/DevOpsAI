Create plain AWS AgentCore k8s-read runtime under:

runtime/aws/agents/test

Do NOT use harness.
Do NOT create harness.json.
Do NOT call Bedrock directly from app code.

Goal:
Create a simple AgentCore-compatible runtime container for a Kubernetes read-only agent.
The AgentCore Agent/Runtime identifier must be passed through environment variables, not hardcoded.

Required env vars:
- AGENTCORE_AGENT_ID
- AGENTCORE_AGENT_ALIAS_ID
- AGENT_NAME=k8s-read-agent
- PORT=8080

Optional env vars:
- LOG_LEVEL=INFO
- DEFAULT_CLUSTER_ID=local
- DEFAULT_NAMESPACE=default

Folder structure:

runtime/aws/agents/test
  app/
    __init__.py
    main.py
    agent.py
    config.py
    logging_config.py
    tools/
      __init__.py
      k8s_read_tools.py
  Dockerfile
  requirements.txt
  README.md
  .env.example

Implement FastAPI service:
- GET /health
- POST /invoke

No real Kubernetes yet.
No MCP yet.
Use embedded dummy Python tools only.

Dummy tools:
1. list_pods(namespace=None, cluster_id=None)
2. get_pod_details(name, namespace=None, cluster_id=None)
3. list_deployments(namespace=None, cluster_id=None)
4. get_deployment_details(name, namespace=None, cluster_id=None)

Routing:
Use simple keyword routing:
- "list pods", "get pods" -> list_pods
- "pod details", "describe pod" -> get_pod_details
- "list deployments", "get deployments" -> list_deployments
- "deployment details", "describe deployment" -> get_deployment_details

Request:
{
  "prompt": "list pods in devops namespace",
  "namespace": "devops",
  "cluster_id": "local"
}

Response:
{
  "agent": "k8s-read-agent",
  "agentcore_agent_id": "<from env>",
  "agentcore_agent_alias_id": "<from env>",
  "tool_used": "list_pods",
  "result": {}
}

Important:
- AGENTCORE_AGENT_ID and AGENTCORE_AGENT_ALIAS_ID must be loaded from env in config.py.
- Do not fail local startup if these are missing. Return null/empty in local mode.
- Add TODO comments where real MCP Gateway call will replace dummy tools later.
- Keep this read-only.
- Do not add action/admin code.
- Use Python 3.12 slim.
- Expose port 8080.
- Start command:
  uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}

README must include:
- local run
- Docker build/run
- env var explanation
- curl examples
- note: AgentCore agent/runtime IDs are injected by deployment environment
- note: no harness used