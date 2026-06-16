# AWS K8s Admin MCP Server

This MCP server exposes mock privileged Kubernetes administration tools for AWS AgentCore validation. It does not connect to a Kubernetes cluster.

Exposed tool names:

- `k8s_admin_delete_resource`
- `k8s_admin_patch_resource`
- `k8s_admin_apply_manifest`
- `k8s_admin_create_namespace`
- `k8s_admin_update_rbac`

All methods return deterministic dummy data with `mock: true` and `privileged: true`.

## Environment

- `DEFAULT_NAMESPACE`
- `LOG_LEVEL`

## Local Run

```bash
cd runtimes/aws/mcp/k8s/admin
docker compose up --build
```

MCP endpoint:

```text
http://localhost:8103/mcp
```

## Docker Build

```bash
docker build -t devopsai/aws-mcp-k8s-admin ./runtimes/aws/mcp/k8s/admin
```
