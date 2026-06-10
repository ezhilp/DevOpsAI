# Kubernetes Admin MCP Server

This MCP server performs generic Kubernetes admin operations for DevOpsAI agents.

## Tools

- `admin_delete_resource`: delete a supported Kubernetes resource by type and name.
- `admin_patch_resource`: patch a supported Kubernetes resource with a JSON patch body.
- `admin_list_supported_resource_types`: list accepted resource type names and aliases.

Accepted aliases include `svc` for service, `rs` for replicaset, `sts` for statefulset, `ds` for daemonset, `pv`, `pvc`, `sa`, `rb`, and `hpa` for horizontal pod autoscaler.

## Local Setup

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.server:app --host 127.0.0.1 --port 8002
```

## Docker

```powershell
docker compose up -d
```

Run tests during Docker build:

```powershell
docker build --progress=plain --build-arg CACHE_BUST=$(Get-Date -Format yyyyMMddHHmmss) --target test -t k8s-admin .
```
