# LangGraph Kubernetes Agent

This module is the DevOpsAI Kubernetes agent. It uses LangGraph to route an incoming prompt through a supervisor and then into one of two Kubernetes sub-agents:

- `reasoning`: read-only inspection, diagnosis, listing, status checks, and explanations.
- `action`: mutating Kubernetes operations such as restart, scale, patch, apply, create, delete, cordon, drain, and related admin tasks.

The agents use MCP tools over streamable HTTP. The FastAPI server exposes direct agent calls, webhook calls, and Open WebUI/OpenAI-compatible chat endpoints.

## Project Layout

```text
app/
  app.py              CLI/smoke-test entry point and call_agent() wrapper
  server.py           FastAPI HTTP endpoints
  agents/
    graph.py          LangGraph supervisor graph
    supervisor_agent.py
    reasoning_agent.py
    action_agent.py
    agent_config.py
    state.py
  auth/
    security.py       Bearer-token auth, OpenWebUI JWT validation, and tool JWT creation
  config/
    api.py            Inbound API auth and OpenWebUI JWT flags
    env.py            .env loading helpers
    llm.py            LLM provider/model settings
    logger.py         Logging configuration
    mcp.py            MCP URLs and tool JWT settings
    prompts.py        Supervisor/reasoning/action prompts
    runtime.py        LangGraph runtime config
  factory/
    llm_factory.py    Chat model construction
    tool_factory.py   MCP client/tool loading
  tools/
    tools.py          Agent-specific MCP tool routing and request headers
  webhook/
    webhook.py        Webhook payload validation and action scheduling helpers
docs/
  ARCHITECTURE.md
  CONTEXT.md
  TASKS.md
specs/
  openwebui-integration.md
  webhook-integration.md
tests/
  test_*.py
```

## Requirements

- Python 3.12
- Dependencies from `requirements.txt`
- A configured `.env` file in this folder
- One LLM provider:
  - OpenAI-compatible API with `OPENAI_API_KEY`, `MODEL`, and `MODEL_URL`
  - or Ollama with `LLM_PROVIDER=ollama`, `MODEL`, and `MODEL_URL`
- MCP Kubernetes tool servers reachable from this agent:
  - `MCP_K8S_READ_URL`
  - `MCP_K8S_ACTION_URL`
  - `MCP_K8S_ADMIN_URL`

The `.env` file should also define the system prompts, inbound API keys, and tool JWT signing settings:

Start from the committed template and fill in local-only values:

```powershell
Copy-Item runtimes/langraph/.env.example runtimes/langraph/.env
```

```env
SUPERVISOR_SYSTEM_PROMPT="..."
REASONING_SYSTEM_PROMPT="..."
ACTION_SYSTEM_PROMPT="..."
WEBHOOK_TOKEN="..."
VALIDATE_OPENWEBUI_API_KEY=true
OPENAI_API_KEY="..."
VALIDATE_OPENWEBUI_USER_JWT=true
DEVOPSAI_JWT_SIGNING_KEY="..."
DEVOPSAI_TOOL_JWT_SIGNING_KEY="..."
DEVOPSAI_TOOL_JWT_TTL_SECONDS=300
```

Prompt values can use escaped newlines such as `\n`; `config.py` converts those into real multi-line prompts.

## Install

From this folder:

```powershell
cd runtimes\langraph
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run `app.py`

`app.py` runs a smoke prompt through the LangGraph supervisor and prints the selected route, elapsed time, and answer.

```powershell
cd runtimes\langraph
.\venv\Scripts\Activate.ps1
$env:PYTHONPATH="."
python -m app.app
```

The smoke prompt currently asks for details about `k3d-devops-ai-agent-0`. Update the prompt in `app.py` or call `call_agent()` from another script for a different request.

## Run `server.py`

Start the FastAPI app with Uvicorn:

```powershell
cd runtimes\langraph
.\venv\Scripts\Activate.ps1
$env:PYTHONPATH="."
uvicorn app.server:app --host 127.0.0.1 --port 8000 --reload
```

Health check:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

Direct agent call:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/reason `
  -ContentType "application/json" `
  -Body '{"prompt":"list pods in namespace default","thread_id":"local-devops-session-1"}'
```

Webhook call:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/webhook `
  -Headers @{ Authorization = "Bearer $env:WEBHOOK_TOKEN" } `
  -ContentType "application/json" `
  -Body '{"invoking_system_type":"alerting","message":"restart pod abc in namespace default and send communication on slack"}'
```

The webhook endpoint schedules the action sub-agent and returns `202 Accepted` with an empty body. Action results are logged by the agent service and are not sent back to the webhook caller.

Before scheduling the action sub-agent, the webhook endpoint runs a temporary payload validation gate. The current approved shape requires one source field (`invoking_system_type`, `system_type`, or `source`) and a non-empty string `message` or `prompt`; `thread_id` is optional but must be a string when provided. Payloads outside that shape are logged and acknowledged with an empty `202 Accepted` without calling the agent.

OpenAI-compatible chat completion:

```powershell
$userJwt = "<signed OpenWebUI user JWT>"
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/chat/completions `
  -Headers @{
    Authorization = "Bearer $env:OPENAI_API_KEY"
    "X-DevOpsAI-User-JWT" = $userJwt
  } `
  -ContentType "application/json" `
  -Body '{"model":"devopsai-supervisor","messages":[{"role":"user","content":"get node status"}]}'
```

## HTTP Endpoints

- `GET /health`: service status and agent topology.
- `POST /reason`: direct unauthenticated local agent call.
- `POST /webhook`: external action entry point protected by `WEBHOOK_TOKEN`; schedules the action sub-agent and returns an empty `202 Accepted`.
- `POST /open-webui/chat`: Open WebUI-friendly chat endpoint. Local test calls can omit auth; authenticated calls use `OPENAI_API_KEY`.
- `GET /v1/models`: OpenAI-compatible model listing protected by `OPENAI_API_KEY`.
- `POST /v1/chat/completions`: OpenAI-compatible chat endpoint protected by `OPENAI_API_KEY`.

## Run With Docker Compose

From this folder:

```powershell
cd runtimes\langraph
docker compose --env-file .env up --build
```

By default the service is published on `AGENT_HOST_PORT` from `.env`, currently `9000`, and listens inside the container on port `8000`.

Docker Compose uses the same MCP endpoint variables as local execution: `MCP_K8S_READ_URL`, `MCP_K8S_ACTION_URL`, and `MCP_K8S_ADMIN_URL`.

## Run Open WebUI

OpenWebUI is managed from `integrations/open_webui/docker-compose.yaml`.

```powershell
cd integrations\open_webui
docker compose --env-file ..\..\runtimes\langraph\.env up -d
```

The Open WebUI service uses the OpenAI-compatible provider for model discovery. Configure `OPENAI_API_KEY` with the service bearer token and point Open WebUI at `http://host.docker.internal:${AGENT_HOST_PORT:-9000}/v1`, where `/v1/models` advertises `devopsai-supervisor`.

For chat requests that require per-user authorization, import `integrations/open_webui/open_webui.py` in OpenWebUI under Workspace > Functions and enable the DevOpsAI Pipe. The Pipe signs `X-DevOpsAI-User-JWT` with `DEVOPSAI_JWT_SIGNING_KEY` and forwards chat requests to `/v1/chat/completions`.

`VALIDATE_OPENWEBUI_USER_JWT=false` disables signature validation for local development; when disabled, the service still extracts unverified user claims if a JWT is present. DevOpsAI signs a separate MCP tool JWT with `DEVOPSAI_TOOL_JWT_SIGNING_KEY` before loading MCP tools, including the user email, groups, role, and agent id for downstream authorization. When MCP URLs point at `gateways/tool_gateway`, that gateway validates the tool JWT and calls OPA before forwarding the requested MCP tool call.

## Verify

Basic import and syntax checks:

```powershell
cd runtimes\langraph
.\venv\Scripts\Activate.ps1
$env:PYTHONPATH="."
python -m compileall app
python -c "import app.server; import app.graph; print('imports ok')"
docker compose --env-file .env config
```
