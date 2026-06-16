# AWS K8s Action MCP Server

This MCP server exposes mock Kubernetes operational action tools for AWS AgentCore validation. It does not connect to a Kubernetes cluster.

Exposed tool names:

- `k8s_action_scale_deployment`
- `k8s_action_rollout_restart_deployment`
- `k8s_action_cordon_node`
- `k8s_action_uncordon_node`
- `k8s_action_set_deployment_image`

All methods return deterministic dummy data with `mock: true`.

## Environment

- `DEFAULT_NAMESPACE`
- `LOG_LEVEL`

## Local Run

```bash
cd runtimes/aws/mcp/k8s/action
docker compose up --build
```

MCP endpoint:

```text
http://localhost:8102/mcp
```

## Docker Build

```bash
docker build -t devopsai/aws-mcp-k8s-action ./runtimes/aws/mcp/k8s/action
```
