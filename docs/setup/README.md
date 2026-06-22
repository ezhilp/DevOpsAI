# DevOpsAI Setup Guide

This folder contains the centralized setup documentation for DevOpsAI.

Recommended setup order:

1. Install required external software from [software.md](software.md).
2. Prepare Python environments using [python.md](python.md).
3. Start local AI hosting tools using [ai-hosting.md](ai-hosting.md).
4. Configure the local database/knowledge-base store using [database.md](database.md).
5. Create a local Kubernetes cluster with [cluster.md](cluster.md).
6. Configure remote access only if another machine needs to reach your local services using [remote-machine.md](remote-machine.md).

## Main Local Services

| Service | Default URL | Purpose |
| --- | --- | --- |
| Open WebUI | `http://127.0.0.1:4000` | Chat UI connected to local LLM hosting. |
| Ollama | `http://127.0.0.1:11434` | Local model hosting. |
| n8n | `http://127.0.0.1:5678` | Workflow, webhook, and automation orchestration. |
| MongoDB | `mongodb://127.0.0.1:27017` | Local knowledge-base style document storage. |
| k3d API | `https://k3d.local:6445` | Local Kubernetes API endpoint. |

## Architecture Intent

DevOpsAI combines chat, webhooks, knowledge-base lookup, and MCP-based operational data gathering. MCP servers should expose trusted details from infrastructure systems such as Kubernetes, on-premise tools, and cloud providers so agents can reduce manual DevOps effort for developer support and monitoring.

For the current Kubernetes path, LangGraph signs MCP tool context and the tool gateway evaluates that context through OPA before forwarding authorized requests to downstream MCP servers. OCP-specific integration is planned later and should not be treated as a complete current-stage feature.
