# Architecture

OpenWebUI connects to DevOpsAI through the LangGraph FastAPI service. LangGraph validates the OpenWebUI user JWT, calls an external OPA proxy for user/session validation, routes the request through the supervisor and sub-agents, and calls MCP tools through the MCP auth proxy.

The MCP auth proxy validates both:
- The user identity and groups forwarded from LangGraph.
- The agent authorization for the specific MCP tools being called.

## Flow

```text
OpenWebUI
  |
  |  Authorization: Bearer <OPEN_WEBUI_API_KEY>
  |  X-DevOpsAI-User-JWT: <OpenWebUI user JWT>
  v
LangGraph FastAPI Service
  |
  |-- validate OpenWebUI service token
  |-- validate OpenWebUI user JWT
  |-- call external OPA proxy for user/session validation
  |-- route prompt through LangGraph supervisor
  |-- select reasoning or action sub-agent
  |-- create DevOpsAI MCP tool JWT with user + agent claims
  v
MCP Auth Proxy
  |
  |-- validate DevOpsAI MCP tool JWT
  |-- authorize user + groups for requested tool
  |-- authorize agent id for requested tool
  v
MCPJungle
  |
  v
MCP Servers
  |
  |-- k8s-read
  |-- k8s-action
  |-- k8s-admin
  v
Kubernetes
```

## CLI Diagram

```text
+------------+      +------------------------+      +----------------+
| OpenWebUI  | ---> | LangGraph FastAPI      | ---> | MCP Auth Proxy |
+------------+      | - service auth         |      | - user authz   |
                    | - user JWT validation  |      | - agent authz  |
                    | - OPA proxy check      |      | - tool authz   |
                    | - supervisor routing   |      +----------------+
                    +------------------------+              |
                                                            v
                                                    +---------------+
                                                    | MCPJungle     |
                                                    +---------------+
                                                            |
                                                            v
                         +----------------+  +----------------+  +----------------+
                         | k8s-read MCP   |  | k8s-action MCP |  | k8s-admin MCP  |
                         +----------------+  +----------------+  +----------------+
                                   \                |                 /
                                    \               |                /
                                     v              v               v
                                            +----------------+
                                            | Kubernetes API |
                                            +----------------+
```
