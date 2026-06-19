# DevOpsAI AWS Runtimes

This folder contains AgentCore-compatible AWS runtime containers for DevOpsAI:

- `k8s/read`: Kubernetes read agent
- `k8s/action`: Kubernetes action agent
- `k8s/admin`: Kubernetes admin agent
- `supervisor`: supervisor agent that discovers and invokes child AgentCore runtimes
- `scripts/build-and-push.ps1`: shared ECR build and push helper

MCP servers are not built from this folder. Pass each leaf agent an external MCP streamable HTTP endpoint with `MCP_SERVER_URL`.

## Local Environment

Create a local env file from the template:

```powershell
Copy-Item runtimes/aws/agents/.env.example runtimes/aws/agents/.env
```

Fill in values locally. Do not commit `runtimes/aws/agents/.env`.

Required for ECR packaging:

- `AWS_ACCOUNT_ID`
- `AWS_REGION`

Common runtime values:

- `MCP_SERVER_URL`
- `AGENT_REGISTRY_IDS`
- `BEDROCK_MODEL_ID`
- `LOG_LEVEL`
- `DEFAULT_NAMESPACE`

## Build And Push

The old per-agent `buildAndPush.ps1` scripts were removed. Use the shared script from the repo root:

```powershell
.\runtimes\aws\agents\scripts\build-and-push.ps1 -Agent k8s-read
.\runtimes\aws\agents\scripts\build-and-push.ps1 -Agent k8s-action
.\runtimes\aws\agents\scripts\build-and-push.ps1 -Agent k8s-admin
.\runtimes\aws\agents\scripts\build-and-push.ps1 -Agent supervisor
```

The script reads `runtimes/aws/agents/.env`, logs in to ECR, builds with Docker Buildx, uses a registry cache, and pushes the image.

Optional overrides:

```powershell
.\runtimes\aws\agents\scripts\build-and-push.ps1 `
  -Agent k8s-action `
  -Tag v2 `
  -Repository agentcore/custom-k8s-action-agent `
  -Platform linux/amd64
```

## Local Compose

Each agent keeps a local compose file. The compose files load `runtimes/aws/agents/.env` and an optional agent-local `.env`.

```powershell
cd runtimes/aws/agents/k8s/action
docker compose up --build
```

For leaf agents, set `MCP_SERVER_URL` in `runtimes/aws/agents/.env` or in the agent-local `.env`.

## Public MCP URL

For local MCP servers that need to be reachable from AWS AgentCore Gateway or
AgentCore runtimes, expose the local MCP port with Cloudflare Tunnel:

```powershell
cloudflared tunnel --url http://localhost:<PORT>
```

Use the generated `https://...trycloudflare.com` URL as the public MCP endpoint,
including the MCP path if your server expects one:

```powershell
MCP_SERVER_URL=https://<generated-subdomain>.trycloudflare.com/mcp
```

Keep the `cloudflared` process running while the AWS runtime or gateway needs to
reach the local server. The generated URL changes each time unless you configure
a named Cloudflare tunnel.

## Security

Do not hardcode account IDs, runtime ARNs, registry IDs, kubeconfig paths, tokens, or URLs that identify private infrastructure. Put local values in `.env` and keep `.env.example` placeholder-only.
