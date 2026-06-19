# AWS K8s Supervisor Agent

AgentCore-compatible Kubernetes supervisor agent that uses Bedrock like the leaf agents, discovers read/action/admin child agents from AWS Agent Registry with IAM, reads each registry record's A2A agent card, and invokes the selected child AgentCore runtime.

## Endpoints

- `GET /health`
- `GET /ping`
- `POST /invoke`
- `POST /invocations`

## Environment

- `AGENTCORE_AGENT_ID`
- `AGENTCORE_AGENT_ALIAS_ID`
- `AGENT_NAME`, default `k8s-supervisor-agent`
- `PORT`, default `8080`
- `LOG_LEVEL`, default `INFO`
- `DEFAULT_NAMESPACE`, default `default`
- `ENVIRONMENT`, default `local`
- `LLM_PROVIDER`, default `bedrock`
- `AWS_REGION`, default `us-east-1`
- `BEDROCK_MODEL_ID`, default `amazon.nova-lite-v1:0`
- `AGENT_REGISTRY_IDS`, comma-separated Agent Registry identifiers to search
- `READ_AGENT_REGISTRY_QUERY`, default `k8s-read-agent`
- `ACTION_AGENT_REGISTRY_QUERY`, default `k8s-action-agent`
- `ADMIN_AGENT_REGISTRY_QUERY`, default `k8s-admin-agent`

Resolution for each child agent:

1. Search AWS Agent Registry using `AGENT_REGISTRY_IDS` and `*_AGENT_REGISTRY_QUERY`
2. Read the inline A2A agent card from `descriptors.a2a.agentCard.inlineContent`
3. If only a card URL is present, fetch that agent card
4. Read the agent card `url`
5. Require that `url` to be an absolute `/invocations` endpoint
6. Sign a direct HTTPS request to that URL with SigV4 using the supervisor runtime IAM role

The supervisor sends the same JSON shape as the leaf agents' `/invocations` endpoint: `{"prompt": "...", "namespace": "..."}`.

The supervisor's AgentCore runtime IAM role needs `bedrock-agentcore:SearchRegistryRecords` for registry discovery and permission to invoke the child AgentCore runtime URLs.

## Local Compose

```bash
cd runtimes/aws/agents/supervisor
docker compose up --build
```

Set `AGENT_REGISTRY_IDS` in `runtimes/aws/agents/.env` or this directory's `.env` before invoking the supervisor.

## Test

```powershell
Invoke-RestMethod -Uri "http://localhost:8080/invocations" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"prompt":"get pod list","namespace":"default"}' |
  ConvertTo-Json -Depth 10
```

## Docker

```powershell
.\runtimes\aws\agents\scripts\build-and-push.ps1 -Agent supervisor
```
