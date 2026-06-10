# Agent Gateway Tasks

## Completed
- Mimic MCP tool methods from Kubernetes tools:
  - `get_resource_details`
  - `list_supported_resource_types`
  - `scale_deployment`
  - `rollout_restart`
  - `delete_resource`
  - `patch_resource`
- Preserve method parameters directly in MCP tool wrapper signatures; no Pydantic request models are used.
- Expect `Authorization: Bearer <token>` header.
- Read the JWT from the MCP streamable HTTP request context.
- Decode DevOpsAI tool JWT with signing key from `DEVOPSAI_TOOL_JWT_SIGNING_KEY`.
- Add `PROCESS_TOOL_CONTEXT` env var to skip JWT decoding and OPA validation for local/dev bypass mode.
- Use fixed DevOpsAI tool JWT algorithm/issuer/audience values from the existing local contract instead of extra env vars.
- Extract user email, role, groups, and agent id from token claims.
- Call OPA service URL with user, agent, tool, action, destructive flag, and parameters.
- Return `403` when OPA denies the request.
- Forward authorized requests to configured downstream Kubernetes MCP URLs with the same JWT header.
- Create centralized logging and simple module-level config modules following the LangGraph local style.
- Create FastAPI project structure.
- Create `README.md` with project overview, environment variables, run commands, and test commands.
- Add tests for auth, routes, OPA denial, unknown tools, and authorized forwarding.
- Create Dockerfile.
- Create `docker-compose.yml` with gateway and OPA service.
- Add starter OPA rules file at `opa/policy.rego`.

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

## Pending issues
- Run live integration tests against downstream Kubernetes MCP services at `/mcp`.
- Expand OPA policy with real organization/group/agent rules.
- Add integration tests once live downstream tool and OPA contracts are finalized.
- Confirm whether the LangGraph runtime should point reasoning/action agents to this gateway URL or keep separate direct tool URLs for local development.
- Ensure `PROCESS_TOOL_CONTEXT=false` is not used in production environments.

## Next recommended step
- Point LangGraph `MCP_K8S_READ_URL`, `MCP_K8S_ACTION_URL`, and `MCP_K8S_ADMIN_URL` to the gateway MCP endpoint or split by gateway policy, then validate a real tool call.
