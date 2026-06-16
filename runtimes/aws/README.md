# DevOpsAI AWS Runtime

This folder contains the first AWS AgentCore implementation for DevOpsAI:

- `agents/k8s/read`: one read-only Kubernetes troubleshooting agent
- `mcp/k8s/read`: one read-only Kubernetes MCP server

This version deliberately does not include supervisor routing, action agents, admin agents, or A2A discovery. It is a directly deployable single read agent that registers the MCP endpoint for the AgentCore harness.

## Architecture

```text
User / AgentCore
  -> agents/k8s/read
  -> registered MCP Gateway or local MCP URL
  -> mcp/k8s/read
  -> Kubernetes cluster
```

The agent runtime has only the `kubernetes.read` capability. Python does not call the LLM or invoke tools directly; the harness/model layer owns reasoning and MCP tool calls. The MCP server exposes only read tools with the `k8s_read_` namespace and does not expose Secrets.

## Local Testing

Run both the agent and MCP read server:

```bash
cd runtimes/aws/agents/k8s/read
docker compose up --build
```

Example prompt:

```bash
curl -X POST http://localhost:8100/invocations \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Get details of pod <pod-name> in namespace <namespace> in cluster <cluster-id>",
    "context": {
      "namespace": "<namespace>",
      "cluster_id": "<cluster-id>"
    }
  }'
```

Inspect the registered MCP endpoint:

```bash
curl http://localhost:8100/tools
```

## Environment Variables

Agent:

- `AWS_REGION`
- `BEDROCK_MODEL_ID`
- `MCP_GATEWAY_URL`
- `MCP_READ_SERVER_URL`
- `MCP_TOOL_ENDPOINT`
- `LOG_LEVEL`
- `AGENT_NAME`
- `ENVIRONMENT`
- `DEFAULT_CLUSTER_ID`

MCP server:

- `KUBE_CONFIG_FILE_PATH`
- `DEFAULT_CLUSTER_ID`
- `LOG_LEVEL`

## Docker Build

```bash
docker build -t devopsai/aws-agent-k8s-read ./runtimes/aws/agents/k8s/read
docker build -t devopsai/aws-mcp-k8s-read ./runtimes/aws/mcp/k8s/read
```

## ECR Packaging

```bash
aws ecr create-repository --repository-name devopsai/aws-agent-k8s-read
aws ecr create-repository --repository-name devopsai/aws-mcp-k8s-read

aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <account-id>.dkr.ecr.<region>.amazonaws.com

docker tag devopsai/aws-agent-k8s-read:latest <account-id>.dkr.ecr.<region>.amazonaws.com/devopsai/aws-agent-k8s-read:latest
docker tag devopsai/aws-mcp-k8s-read:latest <account-id>.dkr.ecr.<region>.amazonaws.com/devopsai/aws-mcp-k8s-read:latest

docker push <account-id>.dkr.ecr.<region>.amazonaws.com/devopsai/aws-agent-k8s-read:latest
docker push <account-id>.dkr.ecr.<region>.amazonaws.com/devopsai/aws-mcp-k8s-read:latest
```

## AgentCore Harness Notes

The agent harness is at `agents/k8s/read/harness.json`. It declares a minimal HTTP runtime, read-only capabilities, MCP server registration, Bedrock configuration placeholders, and an Ollama block for local testing. JSON cannot include comments, so expected fields are documented here instead.

Keep provider/model values configurable with environment variables. Do not bake account IDs, regions, secrets, kubeconfig paths, or model IDs into images.
