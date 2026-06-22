# DevOpsAI Tool Gateway

FastAPI-hosted MCP authorization gateway for DevOpsAI agents invoking Kubernetes MCP tool methods. OPA authorization is implemented in this gateway and is enabled by default when `PROCESS_TOOL_CONTEXT=true`.

The gateway:

- accepts tool JWTs in the MCP streamable HTTP `Authorization: Bearer <token>` header
- decodes user, group, role, and agent claims
- calls OPA before invoking a tool and requires an allow decision
- forwards authorized calls to the configured downstream Kubernetes MCP servers with the same header
- exposes same-named MCP tools for the current Kubernetes MCP tool methods

## MCP Endpoint

Run the service with Uvicorn and connect MCP clients to:

```text
http://localhost:8080/mcp
```

## Tools

- `read_get_resource_details(resource_type, name, namespace=None, cluster_id=None)`
- `read_list_supported_resource_types()`
- `action_scale_deployment(namespace, deployment_name, replica_count, cluster_id=None)`
- `action_rollout_restart(namespace, deployment_name, cluster_id=None)`
- `admin_delete_resource(resource_type, name, namespace=None, cluster_id=None)`
- `admin_patch_resource(resource_type, name, patch_json, namespace=None, cluster_id=None)`

## Configuration

Copy `.env.example` to `.env` in this directory or pass environment variables:

```env
DEVOPSAI_TOOL_JWT_SIGNING_KEY=
PROCESS_TOOL_CONTEXT=true
OPA_URL=http://localhost:8181/v1/data/devopsai/agent_gateway/allow
MCP_K8S_READ_URL=http://localhost:8000/mcp
MCP_K8S_ACTION_URL=http://localhost:8001/mcp
MCP_K8S_ADMIN_URL=http://localhost:8002/mcp
MCP_K8S_READ_TOOL_NAME_PREFIX=
MCP_K8S_ACTION_TOOL_NAME_PREFIX=
MCP_K8S_ADMIN_TOOL_NAME_PREFIX=
LOG_LEVEL=INFO
```

Set `PROCESS_TOOL_CONTEXT=false` for local bypass mode. In bypass mode the gateway does not require the `Authorization` header, does not decode the JWT, and does not call OPA. If a caller still sends `Authorization`, the gateway forwards it to the downstream MCP server.

Leave the `MCP_K8S_*_TOOL_NAME_PREFIX` variables empty when the gateway calls the Kubernetes MCP tools directly. The gateway exposes and calls the same prefixed tool names as the downstream servers. When testing through MCP Jungle groups, set these variables to the group prefixes MCP Jungle exposes:

```env
MCP_K8S_READ_TOOL_NAME_PREFIX=k8s-read__
MCP_K8S_ACTION_TOOL_NAME_PREFIX=k8s-action__
MCP_K8S_ADMIN_TOOL_NAME_PREFIX=k8s-admin__
```

## Run Locally

```powershell
cd gateways/tool_gateway
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.server:app --reload --host 0.0.0.0 --port 8080
```

## Run With Docker Compose

```powershell
cd gateways/tool_gateway
docker compose up --build
```

OPA is included in `docker-compose.yml` and loads `opa/policy.rego`. The gateway sends user claims, group claims, role, agent id, selected tool name, and tool arguments to the policy endpoint configured by `OPA_URL`.

## Test

```powershell
cd gateways/tool_gateway
pytest tests -vv
```

## Example Client Configuration

LangGraph loads MCP tools with streamable HTTP and passes the signed JWT header:

```python
{
    "transport": "streamable_http",
    "url": "http://localhost:8080/mcp",
    "headers": {"Authorization": f"Bearer {tool_jwt}"},
}
```
