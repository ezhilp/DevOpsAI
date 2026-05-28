# MCP Servers

DevOpsAI uses MCP servers to expose trusted operational context to agents. MCP servers should provide focused access to data sources such as Kubernetes, on-premise platforms, and cloud providers so agents can answer support and monitoring questions with current infrastructure details.

See the [Model Context Protocol documentation](https://modelcontextprotocol.io/) for protocol details.

## Current Servers

* [k8s-read](k8s-read/README.md) - Reads Kubernetes pod, deployment, service, ingress, and node data.

## Run a Python MCP Server

From the MCP server folder:

```powershell
uvicorn app.server:app --host 127.0.0.1 --port 8000
```

Python environment setup is documented in [../docs/setup/python.md](../docs/setup/python.md).

## MCP Inspector

Install [Node.js](https://nodejs.org/) and run:

```powershell
npx @modelcontextprotocol/inspector
```

Use these inspector settings for the local Kubernetes read server:

* Transport Type: `Streamable HTTP`
* URL: `http://127.0.0.1:8000/mcp`
* Connection Type: `Via Proxy`
