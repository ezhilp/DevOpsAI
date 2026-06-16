# AgentCore Test K8s Read Runtime

Plain FastAPI runtime container for a Kubernetes read-only AgentCore test agent. The runtime initializes a small LangGraph graph from environment variables and uses embedded dummy read tools for validation testing.

No harness is used. AgentCore agent/runtime IDs are injected by the deployment environment through env vars. Local testing uses Ollama model settings; AgentCore defaults to Amazon Nova Lite metadata.

## Environment

- `AGENTCORE_AGENT_ID`: AgentCore agent ID injected by deployment. Optional locally.
- `AGENTCORE_AGENT_ALIAS_ID`: AgentCore alias ID injected by deployment. Optional locally.
- `AGENT_NAME`: defaults to `k8s-read-agent`.
- `PORT`: defaults to `8080`.
- `LOG_LEVEL`: defaults to `INFO`.
- `DEFAULT_NAMESPACE`: defaults to `default`.
- `ENVIRONMENT`: defaults to `local`.
- `LLM_PROVIDER`: defaults to `ollama` locally and `bedrock` otherwise.
- `OLLAMA_BASE_URL`: use `http://localhost:11434` for a bare local Python run, or `http://ollama:11434` in Docker Compose.
- `OLLAMA_MODEL`: defaults to `llama3.1`.
- `AWS_REGION`: defaults to `us-east-1`.
- `BEDROCK_MODEL_ID`: defaults to `amazon.nova-lite-v1:0`.

## Local Run

```bash
cd runtimes/aws/agents/test
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:AGENT_NAME="k8s-read-agent"
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

## Docker Build And Run

```bash
docker build -t devopsai/agentcore-test-k8s-read .
docker run --rm -p 8080:8080 --env-file .env.example devopsai/agentcore-test-k8s-read
```

## Docker Compose With Ollama

```bash
cd runtimes/aws/agents/test
docker compose up --build
```

The compose file runs:

- `agent` at `http://localhost:8080`
- `ollama` at `http://localhost:11434`

Inside Docker, the agent reaches Ollama at `http://ollama:11434`.

## Curl Examples

```bash
curl http://localhost:8080/health
```

```bash
curl -X POST http://localhost:8080/invoke \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "list pods in devops namespace",
    "namespace": "devops"
  }'
```

```bash
curl -X POST http://localhost:8080/invoke \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "describe deployment api",
    "namespace": "devops"
  }'
```

## Notes

This runtime uses embedded dummy Python tools only. It is read-only and contains no action/admin logic.

TODO markers in the dummy tools show where read-only MCP Gateway calls should replace local data later.
