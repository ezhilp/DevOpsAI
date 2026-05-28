# Kubernetes Read MCP Server

This MCP server reads Kubernetes pod, deployment, service, ingress, and node data so DevOpsAI agents can reason over current cluster state.

## Local Setup

Create a Python environment:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the server:

```powershell
uvicorn app.server:app --host 127.0.0.1 --port 8000
```

More Python setup details are in [../../docs/setup/python.md](../../docs/setup/python.md).

## Docker

Start with Docker Compose:

```powershell
docker compose up -d
```

Build the image:

```powershell
docker build -t mcp-k8s-read:v0.0.1 .
```

Run tests during Docker build:

```powershell
docker build --progress=plain --build-arg CACHE_BUST=$(Get-Date -Format yyyyMMddHHmmss) --target test -t k8s-read .
```

## Local Cluster Access from Docker

If the container connects to a local Kubernetes cluster, update the kubeconfig used by the container so the API server is reachable from Docker.

Example:

```yaml
server: https://host.docker.internal:6445
insecure-skip-tls-verify: true
```

Use the actual API port from your local cluster configuration. The standard DevOpsAI k3d setup uses `6445`; see [../../docs/setup/cluster.md](../../docs/setup/cluster.md).
