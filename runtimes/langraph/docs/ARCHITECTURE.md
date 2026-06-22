# Architecture

OpenWebUI connects to DevOpsAI through the LangGraph FastAPI service. LangGraph
validates the OpenWebUI service token, reads the forwarded OpenWebUI user JWT,
builds user context for downstream authorization, and routes the prompt through
the supervisor graph.

When an agent needs Kubernetes tools, LangGraph creates a DevOpsAI MCP tool JWT
that carries the user and agent claims. The downstream MCP layer can be either
MCPJungle or a gateway/tool_gateway deployment. In the gateway path, the
tool_gateway uses the OPA engine to evaluate the user, groups, role, agent id,
requested tool, and tool arguments before forwarding the request to the MCP
server.

The downstream MCP authorization layer validates:

- The user identity and groups forwarded from LangGraph.
- The selected agent id, such as `REASONING_AGENT_V1` or `ACTION_AGENT_V1`.
- The requested Kubernetes MCP tool and backend route.

## Flow

```text
OpenWebUI
  |
  |  Authorization: Bearer <OPENAI_API_KEY>
  |  X-DevOpsAI-User-JWT: <OpenWebUI user JWT>
  v
LangGraph FastAPI Service
  |
  |-- validate OpenWebUI service token
  |-- validate OpenWebUI user JWT
  |-- build user context for downstream tool authorization
  |-- route prompt through LangGraph supervisor
  |-- select reasoning or action sub-agent
  |-- create DevOpsAI MCP tool JWT with user + agent claims
  v
MCP Backend
  |
  |-- option A: MCPJungle
  |-- option B: gateway/tool_gateway with OPA evaluation
  |-- validate DevOpsAI MCP tool JWT
  |-- evaluate user, groups, agent id, and requested tool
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
+------------+      +------------------------+      +----------------------+
| OpenWebUI  | ---> | LangGraph FastAPI      | ---> | MCP Backend          |
+------------+      | - service auth         |      | - MCPJungle or       |
                    | - user JWT validation  |      |   tool_gateway       |
                    | - user context         |      | - tool JWT auth      |
                    | - supervisor routing   |      | - OPA tool eval      |
                    | - tool JWT creation    |      +----------------------+
                    +------------------------+                 |
                                                             |
                                +------------------+------------------+
                                |                                     |
                                v                                     v
                        +---------------+                     +---------------+
                        | MCPJungle     |                     | tool_gateway  |
                        | direct route  |                     | OPA engine    |
                        +---------------+                     +---------------+
                                \                                     /
                                 \                                   /
                                  v                                 v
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

## MCP Routes

The LangGraph runtime loads MCP tools over streamable HTTP:

- `MCP_K8S_READ_URL` for the reasoning agent.
- `MCP_K8S_ACTION_URL` for action-agent workload changes.
- `MCP_K8S_ADMIN_URL` for admin-capable action-agent operations.

Each request includes `Authorization: Bearer <DevOpsAI MCP tool JWT>`. That JWT
contains the user identity, groups, role, and agent id so MCPJungle or
tool_gateway can make the downstream authorization decision.
