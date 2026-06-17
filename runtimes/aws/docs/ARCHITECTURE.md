# AWS Runtime Architecture

The AWS runtime packages DevOpsAI as AgentCore-compatible containers. A caller
invokes the supervisor runtime, the supervisor uses Bedrock through LangGraph to
choose the right Kubernetes child agent, and AWS Agent Registry provides the child
agent card used to find the runtime invocation URL.

Leaf agents do not bundle MCP servers. Each leaf agent connects to its matching
MCP Gateway through `MCP_SERVER_URL`: read, action, or admin. Cedar authorization
is coarse-grained at the gateway layer, so each gateway has its own attached
policy before forwarding approved tool calls to the matching MCP server.

## Runtime Roles

- `supervisor`: routes requests to exactly one Kubernetes child agent unless the
  user asks for a multi-step workflow.
- `k8s-read`: handles inspection, listing, logs, status, describes, and
  troubleshooting requests.
- `k8s-action`: handles workload changes such as restart, rollout restart, scale,
  apply, patch, create, update, and delete.
- `k8s-admin`: handles privileged cluster administration such as cordon, uncordon,
  drain, node administration, namespace administration, and policy-level work.

## Request Flow

```text
Client / Caller
  |
  |  POST /invocations
  v
Supervisor AgentCore Runtime
  |
  |-- receive prompt and optional namespace
  |-- route prompt through LangGraph supervisor
  |-- select read, action, or admin child agent
  |-- search AWS Agent Registry
  |-- read child agent card
  |-- invoke child AgentCore runtime with SigV4
  v
AWS Agent Registry
  |
  |-- stores child agent cards
  |-- returns inline agent card or agent-card URL
  v
Child AgentCore Runtime
  |
  |-- k8s-read
  |-- k8s-action
  |-- k8s-admin
  |-- connect to matching MCP Gateway through MCP_SERVER_URL
  v
MCP Gateways
  |
  |-- k8s-read gateway evaluates read Cedar policy
  |-- k8s-action gateway evaluates action Cedar policy
  |-- k8s-admin gateway evaluates admin Cedar policy
  |-- forward approved requests to matching MCP server
  v
MCP Servers
  |
  |-- k8s-read
  |-- k8s-action
  |-- k8s-admin
  v
Kubernetes API
```

## CLI Diagram

```text
+----------------+      +------------------------+      +----------------------+
| Client / Caller| ---> | Supervisor AgentCore   | ---> | AWS Agent Registry   |
+----------------+      | - LangGraph routing    |      | - agent cards        |
                        | - Bedrock model        |      | - invocation URLs    |
                        | - child agent select   |      +----------------------+
                        | - SigV4 invocation     |                 |
                        +------------------------+                 |
                                      |                            |
                                      | read child agent card      |
                                      v                            |
                    +----------------+  +----------------+  +----------------+
                    | k8s-read       |  | k8s-action     |  | k8s-admin      |
                    | AgentCore      |  | AgentCore      |  | AgentCore      |
                    +----------------+  +----------------+  +----------------+
                              \                |                 /
                               \               | MCP_SERVER_URL /
                                v              v               v
                    +----------------+  +----------------+  +----------------+
                    | read gateway   |  | action gateway |  | admin gateway  |
                    | Cedar policy   |  | Cedar policy   |  | Cedar policy   |
                    +----------------+  +----------------+  +----------------+
                              \                |                 /
                               \               |                /
                                v              v               v
                    +----------------+  +----------------+  +----------------+
                    | k8s-read MCP   |  | k8s-action MCP |  | k8s-admin MCP  |
                    +----------------+  +----------------+  +----------------+
                              \                |                 /
                               \               |                /
                                v              v               v
                                      +------------------+
                                      | Kubernetes API   |
                                      +------------------+
```

## Discovery And Invocation

The supervisor discovers child agents at request time:

1. It searches `AGENT_REGISTRY_IDS` with one of:
   `READ_AGENT_REGISTRY_QUERY`, `ACTION_AGENT_REGISTRY_QUERY`, or
   `ADMIN_AGENT_REGISTRY_QUERY`.
2. It extracts either an inline agent card or an agent-card URL from the registry
   record. The agent card identifies the child runtime invocation URL.
3. It validates that the card exposes an absolute HTTP(S) `/invocations` URL.
4. It invokes the child runtime with a SigV4-signed `POST` request and a new
   `X-Amzn-Bedrock-AgentCore-Runtime-Session-Id`.

## Gateway Authorization

Each child AgentCore runtime sends MCP traffic to the gateway configured by its
`MCP_SERVER_URL`. There are separate gateways for read, action, and admin because
Cedar policy is attached and evaluated at the gateway level. Approved requests
continue to the matching Kubernetes MCP server; denied requests stop at that
gateway.

## Configuration

Common environment values are defined in `runtimes/aws/.env.example`:

- `AWS_REGION`
- `BEDROCK_MODEL_ID`
- `AGENT_REGISTRY_IDS`
- `READ_AGENT_REGISTRY_QUERY`
- `ACTION_AGENT_REGISTRY_QUERY`
- `ADMIN_AGENT_REGISTRY_QUERY`
- `MCP_SERVER_URL`
- `MCP_SERVER_NAME`
- `DEFAULT_NAMESPACE`
- `LOG_LEVEL`

Set `AGENT_REGISTRY_IDS` for the supervisor. Set `MCP_SERVER_URL` for each leaf
agent so it can reach the correct read, action, or admin MCP Gateway.

## Security Boundaries

- Supervisor-to-registry access uses the supervisor runtime IAM role.
- Supervisor-to-child runtime calls are signed with SigV4 for
  `bedrock-agentcore`.
- AWS Agent Registry records provide agent cards for child runtime discovery.
- Leaf agents call MCP tools through their configured read, action, or admin MCP
  Gateway.
- Each MCP Gateway evaluates its attached Cedar policy before forwarding tool
  calls.
- Runtime-specific secrets, account IDs, registry IDs, ARNs, private URLs, and
  kubeconfig paths belong in local `.env` files or deployment configuration, not
  in committed documentation.
