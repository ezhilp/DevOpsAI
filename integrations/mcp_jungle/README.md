# MCPJungle Integration

This optional integration runs MCPJungle with local Kubernetes MCP servers for development and testing.

Use this setup to experiment with grouped MCP tools before replacing it with your own deployment, auth proxy, or custom MCP routing implementation.

## Run

```powershell
docker compose up -d
docker compose -f docker-compose.yaml up -d --build
docker compose stop
```

## Endpoints

- MCPJungle UI: `http://localhost:8080`
- MCPJungle MCP endpoint: `http://localhost:8080/mcp`
- k8s-read MCP server: `http://localhost:8000/mcp`
- k8s-action MCP server: `http://localhost:8001/mcp`
- k8s-admin MCP server: `http://localhost:8002/mcp`

## Notes

- The included MCP servers are mounted for local testing.
- The kubeconfig path is local-machine specific; update the volume paths before running on another machine.
- Tool group creation is currently manual in MCPJungle.
- For production, replace this with a custom MCPJungle or MCP auth proxy implementation that matches your authorization and deployment model.

