# Kubernetes Action MCP Server

This MCP server performs Kubernetes deployment actions for DevOpsAI agents.

## Tools

- `action_scale_deployment`: set the replica count for a deployment.
- `action_rollout_restart`: restart a deployment by patching its pod template restart annotation.

## Local Setup

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.server:app --host 127.0.0.1 --port 8001
```

## Docker

```powershell
docker compose up -d
```

Run tests during Docker build:

```powershell
docker build --progress=plain --build-arg CACHE_BUST=$(Get-Date -Format yyyyMMddHHmmss) --target test -t k8s-action .
```
