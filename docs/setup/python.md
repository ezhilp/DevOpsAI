# Python Setup

DevOpsAI uses Python for agents and MCP servers. Create a virtual environment per module so dependencies stay isolated.

## Windows PowerShell

From a module folder that contains a `requirements.txt` file:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Deactivate when finished:

```powershell
deactivate
```

## Linux or macOS

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Deactivate when finished:

```bash
deactivate
```

## Current Python Modules

| Module | Requirements file |
| --- | --- |
| Kubernetes reasoning agent | `agents/k8s-reasoning-agent/requirements.txt` |
| Kubernetes read MCP server | `mcp/k8s-read/requirements.txt` |

## Run an MCP Server Locally

From the MCP server folder, install dependencies and run:

```powershell
uvicorn app.server:app --host 127.0.0.1 --port 8000
```

For the Kubernetes read MCP server:

```powershell
cd mcp\k8s-read
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.server:app --host 127.0.0.1 --port 8000
```

## Test Python Modules

Run tests from the module folder when tests exist:

```powershell
pytest
```
