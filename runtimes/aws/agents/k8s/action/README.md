# AWS K8s Action Agent

AgentCore-compatible Kubernetes action agent.

This runtime keeps a FastAPI + LangGraph shape and receives an MCP server URL from env vars. It loads those MCP tools, passes them to a LangGraph ReAct agent, and lets the LLM decide which workload action tool to call.

## Endpoints

- `GET /health`
- `GET /ping`
- `POST /invoke`
- `POST /invocations`

## Environment

- `AGENTCORE_AGENT_ID`
- `AGENTCORE_AGENT_ALIAS_ID`
- `AGENT_NAME`, default `k8s-action-agent`
- `PORT`, default `8080`
- `LOG_LEVEL`, default `INFO`
- `DEFAULT_NAMESPACE`, default `default`
- `ENVIRONMENT`, default `local`
- `LLM_PROVIDER`, default `bedrock`
- `AWS_REGION`, default `us-east-1`
- `BEDROCK_MODEL_ID`, default `amazon.nova-lite-v1:0`
- `MCP_SERVER_NAME`, default `k8s_action`
- `MCP_SERVER_URL`, MCP streamable HTTP URL, for example `http://<IP>:<port>`

## Local Compose

Set `MCP_SERVER_URL` in `runtimes/aws/agents/.env` or this directory's `.env` before starting compose.

```bash
cd runtimes/aws/agents/k8s/action
docker compose up --build
```

This starts the action agent on `http://localhost:8080`.

## Test

```powershell
Invoke-RestMethod -Uri "http://localhost:8080/invocations" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"prompt":"restart deployment my-app in namespace default"}' |
  ConvertTo-Json -Depth 10
```

Expected `available_tools` includes `k8s_action`; `tool_used` is populated from the tool the LLM actually called.

## Docker

```powershell
.\runtimes\aws\agents\scripts\build-and-push.ps1 -Agent k8s-action
```
