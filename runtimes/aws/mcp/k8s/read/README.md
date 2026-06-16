# AWS K8s Read MCP Server

This MCP server exposes mock read-only Kubernetes tools for AWS AgentCore validation. It does not connect to a Kubernetes cluster and does not require kubeconfig.

Exposed tool names:

- `k8s_read_get_resource_details`
- `k8s_read_list_supported_resource_types`
- `k8s_read_list_pods`
- `k8s_read_get_pod_details`
- `k8s_read_list_deployments`
- `k8s_read_get_deployment_details`
- `k8s_read_get_pod_logs`

The server intentionally does not expose Kubernetes Secrets or any action/admin/destructive tools. Tool annotations preserve:

- `readOnlyHint: true`
- `destructiveHint: false`
- `idempotentHint: true`

## Required Environment

- `DEFAULT_NAMESPACE`
- `LOG_LEVEL`

All methods return deterministic dummy data for validation testing.

## Local Run

```bash
cd runtimes/aws/mcp/k8s/read
docker compose up --build
```

The MCP streamable HTTP endpoint is available at:

```text
http://localhost:8101/mcp
```

## Docker Build

```bash
docker build -t devopsai/aws-mcp-k8s-read ./runtimes/aws/mcp/k8s/read
```

## ECR Push

```bash
aws ecr create-repository --repository-name devopsai/aws-mcp-k8s-read

aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <account-id>.dkr.ecr.<region>.amazonaws.com

docker tag devopsai/aws-mcp-k8s-read:latest <account-id>.dkr.ecr.<region>.amazonaws.com/devopsai/aws-mcp-k8s-read:latest
docker push <account-id>.dkr.ecr.<region>.amazonaws.com/devopsai/aws-mcp-k8s-read:latest
```

## Deployment Notes

This image is intended for AgentCore and integration validation where a real cluster is not available. Replace the mock methods with MCP Gateway-backed Kubernetes reads when moving beyond validation.
