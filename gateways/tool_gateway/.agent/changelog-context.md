# Changelog Context

## 2026-06-07

### What changed
- Built `gateways/agent_gateway` as a FastAPI-hosted MCP project.
- Added bearer JWT validation for DevOpsAI tool tokens.
- Added OPA authorization service integration.
- Added per-tool `@mcp.tool` wrappers matching Kubernetes MCP tool method names.
- Removed REST `@app.post` route wrappers.
- Replaced Pydantic request models with direct tool-style MCP parameters in `server.py`.
- Replaced cached settings class with simple module-level config constants.
- Removed unnecessary JWT algorithm, issuer, and audience environment variables.
- Added downstream MCP tool forwarding based on a central registry.
- Added `PROCESS_TOOL_CONTEXT` env var to bypass JWT context processing and OPA validation when disabled.
- Added centralized config and logging.
- Added Dockerfile, Docker Compose, and starter OPA policy.
- Added README and pytest coverage.

### Files changed
- `gateways/agent_gateway/app/__init__.py`
- `gateways/agent_gateway/app/auth.py`
- `gateways/agent_gateway/app/config.py`
- `gateways/agent_gateway/app/logger.py`
- `gateways/agent_gateway/app/models.py`
- `gateways/agent_gateway/app/server.py`
- `gateways/agent_gateway/app/tool_registry.py`
- `gateways/agent_gateway/app/services/__init__.py`
- `gateways/agent_gateway/app/services/opa.py`
- `gateways/agent_gateway/app/services/tool_gateway.py`
- `gateways/agent_gateway/requirements.txt`
- `gateways/agent_gateway/Dockerfile`
- `gateways/agent_gateway/docker-compose.yml`
- `gateways/agent_gateway/opa/policy.rego`
- `gateways/agent_gateway/README.md`
- `gateways/agent_gateway/tests/conftest.py`
- `gateways/agent_gateway/tests/test_auth.py`
- `gateways/agent_gateway/tests/test_server.py`
- `gateways/agent_gateway/tests/test_services.py`
- `gateways/agent_gateway/.agent/CONTEXT.md`
- `gateways/agent_gateway/.agent/TASKS.md`
- `gateways/agent_gateway/.agent/changelog-context.md`

### How to run/test
```powershell
cd gateways/agent_gateway
pip install -r requirements.txt
uvicorn app.server:app --reload --host 0.0.0.0 --port 8080
```

```powershell
cd gateways/agent_gateway
pytest tests -vv
```

### Pending issues
- Downstream tool forwarding now uses MCP streamable HTTP and requires downstream URLs ending in `/mcp`.
- Starter OPA policy needs real authorization rules for production.
- Integration tests still need live OPA and downstream tool services.
- LangGraph endpoint routing through the gateway still needs an end-to-end validation pass.
- `PROCESS_TOOL_CONTEXT=false` should remain a local/dev bypass only.

### Next recommended step
- Run an end-to-end MCP call through LangGraph, the gateway, OPA, and one Kubernetes MCP server.
