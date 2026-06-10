# DevOpsAI Agent Gateway Context

## What changed
- Created a Python 3.12 FastAPI-hosted MCP project for `gateways/agent_gateway`.
- Added JWT bearer authentication for DevOpsAI tool tokens.
- Added OPA authorization before tool invocation.
- Added same-named `@mcp.tool` wrappers that mimic the current Kubernetes MCP tool methods.
- Tool wrappers read the JWT from the streamable HTTP `Authorization` header passed by LangGraph.
- Added direct tool-style method parameters in `server.py`; no Pydantic request models or `@app.post` routes are used.
- Authorized calls are forwarded to downstream Kubernetes MCP servers with `ClientSession.call_tool`.
- Added `PROCESS_TOOL_CONTEXT` env var. When `false`, the gateway skips Authorization header requirement, JWT decoding, and OPA validation, then forwards directly to downstream MCP tools.
- Added simple module-level environment config and logging modules following the LangGraph local pattern.
- Removed configurable JWT algorithm, issuer, and audience env vars; the gateway uses the existing DevOpsAI tool JWT contract.
- Added Dockerfile, Docker Compose, and an OPA policy file.
- Added pytest coverage for authentication, route behavior, and authorization forwarding.

## Files changed
- `app/server.py`
- `app/auth.py`
- `app/config.py`
- `app/logger.py`
- `app/models.py`
- `app/tool_registry.py`
- `app/services/opa.py`
- `app/services/tool_gateway.py`
- `app/config.py`
- `requirements.txt`
- `Dockerfile`
- `docker-compose.yml`
- `opa/policy.rego`
- `README.md`
- `tests/conftest.py`
- `tests/test_auth.py`
- `tests/test_server.py`
- `tests/test_services.py`
- `.agent/CONTEXT.md`
- `.agent/TASKS.md`
- `.agent/changelog-context.md`

## How to run/test
```powershell
cd gateways/agent_gateway
pip install -r requirements.txt
uvicorn app.server:app --reload --host 0.0.0.0 --port 8080
```

```powershell
cd gateways/agent_gateway
pytest tests -vv
```

Docker Compose:

```powershell
cd gateways/agent_gateway
docker compose up --build
```

## Pending issues
- Downstream Kubernetes MCP service URLs must include the streamable HTTP path, for example `http://localhost:8000/mcp`.
- OPA policy is intentionally starter-level: read tools allow any authenticated email, action tools require `operator`, admin tools require `admin`, and `platform-admins` bypasses tool-specific role checks.
- Local tests use short test JWT secrets and trigger PyJWT insecure key length warnings; production secrets must be longer high-entropy values.
- Integration testing with live MCP servers and OPA is still pending.
- `PROCESS_TOOL_CONTEXT=false` is a bypass mode intended for local/dev validation, not production authorization.

## Next recommended step
- Run the gateway with LangGraph pointed at `http://localhost:8080/mcp` and validate one read tool call end to end through OPA and the downstream Kubernetes MCP read server.
