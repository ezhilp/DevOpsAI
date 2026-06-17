# Integrations

This directory contains optional tools for local testing and demos.

These integrations are not required for the core DevOpsAI runtime. Use them to test the LangGraph agent, OpenWebUI pipe flow, MCPJungle routing, and local chat behavior while developing.

## Included Tools

- `chat_ui`: Lightweight local test UI for sending prompts to the LangGraph agent.
- `open_webui`: OpenWebUI compose and DevOpsAI JWT Pipe function.
- `mcp_jungle`: Local MCPJungle compose setup for experimenting with grouped MCP tool servers.

## Customization

Treat these tools as examples. Change them, replace them, or build custom implementations that match your deployment model. Production environments should define their own auth, routing, persistence, and policy integration choices.

## Testing

Run integration helper tests where available:

```powershell
cd integrations\chat_ui
python -m unittest discover -s tests
```

Validate compose files before starting services:

```powershell
cd integrations\mcp_jungle
docker compose config
```

From the repo root:

```powershell
cd integrations\open_webui
docker compose --env-file ..\..\runtimes\langraph\.env config
```
