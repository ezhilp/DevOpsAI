# AWS K8s Read Agent

AgentCore-compatible Kubernetes read agent based on `runtimes/aws/agents/test`.

This runtime keeps the FastAPI + LangGraph shape from the test agent, but it does not use embedded dummy tools. It receives an MCP server URL from env vars, loads those MCP tools, passes them to a LangGraph ReAct agent, and lets the LLM decide which tool to call.

## Endpoints

- `GET /health`
- `GET /ping`
- `POST /invoke`
- `POST /invocations`

## Environment

- `AGENTCORE_AGENT_ID`
- `AGENTCORE_AGENT_ALIAS_ID`
- `AGENT_NAME`, default `k8s-read-agent`
- `PORT`, default `8080`
- `LOG_LEVEL`, default `INFO`
- `DEFAULT_NAMESPACE`, default `default`
- `ENVIRONMENT`, default `local`
- `LLM_PROVIDER`, default `bedrock`
- `AWS_REGION`, default `us-east-1`
- `BEDROCK_MODEL_ID`, default `amazon.nova-lite-v1:0`
- `MCP_SERVER_NAME`, default `k8s_read`
- `MCP_SERVER_URL`, MCP streamable HTTP URL, for example `http://<IP>:<port>`

## Local Compose

```bash
cd runtimes/aws/agents/k8s/read
docker compose up --build
```

This starts:

- read agent on `http://localhost:8080`
- mock read MCP server on `http://localhost:8101/mcp`

Inside compose, the agent receives `MCP_SERVER_URL=http://mcp-k8s-read:8000/mcp`.

## Test

```powershell
Invoke-RestMethod -Uri "http://localhost:8080/invocations" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"prompt":"get pod list"}' |
  ConvertTo-Json -Depth 10
```

Expected `available_tools` includes `k8s_read_list_pods`; `tool_used` is populated from the tool the LLM actually called.

## Docker

```bash
docker build -t devopsai/aws-agent-k8s-read ./runtimes/aws/agents/k8s/read
```
