# DevOpsAI

DevOpsAI is an agentic AI platform for reducing day-to-day DevOps support effort for development teams. The project is intended to interact through chat and webhooks, check an internal knowledge base, and use MCP servers to gather relevant operational details from sources such as Kubernetes, on-premise platforms, and cloud providers.

The goal is to help with developer support, environment checks, incident triage, and monitoring workflows by combining LLM reasoning with trusted operational data. The current Kubernetes path includes MCP tool access, signed tool context, and an OPA-backed tool gateway for authorization. OpenShift Container Platform (OCP) support is planned for a later stage of the project.

## What It Does

DevOpsAI is designed to:

* Receive questions and events from chat tools, webhook workflows, and automation systems.
* Check a knowledge base for known runbooks, environment notes, troubleshooting steps, and support history.
* Use MCP servers to fetch live or near-live details from infrastructure sources.
* Reason over Kubernetes resources such as pods, services, ingress, deployments, and nodes.
* Authorize MCP tool calls through the OPA-backed tool gateway when running the gateway path.
* Connect with AI hosting tools such as Ollama, Open WebUI, and n8n for local development and workflow automation.
* Reduce repetitive DevOps work needed to support developers and monitor environments.

## Repository Layout

| Path | Purpose |
| --- | --- |
| `runtimes/` | Agent runtimes, including the local LangGraph runtime and AWS AgentCore-compatible runtimes. |
| `tools/` | MCP tool servers that expose operational data to agents. |
| `gateways/` | Authorization and routing gateways for MCP tool access. |
| `integrations/` | Optional local integrations such as chat UI, OpenWebUI, Ollama, and MCPJungle. |
| `deploy/` | Kubernetes manifests, Kustomize overlays, and deployment examples. |
| `infrastructure/` | Infrastructure-as-code modules and examples. |
| `docs/setup/` | Centralized setup instructions for software, Python, AI hosting, database, cluster, and remote access. |
| `docs/development/` | Contributor notes that are not required for running the platform. |

## Setup Documentation

Start here:

* [Setup index](docs/setup/README.md)
* [External software prerequisites](docs/setup/software.md)
* [Python setup](docs/setup/python.md)
* [AI hosting setup](docs/setup/ai-hosting.md)
* [Database and knowledge base setup](docs/setup/database.md)
* [k3d cluster setup](docs/setup/cluster.md)
* [Remote machine access](docs/setup/remote-machine.md)

Project-specific docs:

* [Integrations overview](integrations/README.md)
* [Ollama integration](integrations/ollama/README.md)
* [OpenWebUI integration](integrations/open_webui/README.md)
* [MCP tools overview](tools/k8s/README.md)
* [Kubernetes read MCP server](tools/k8s/read/README.md)
* [Tool gateway](gateways/tool_gateway/README.md)
* [Kustomize deployment docs](deploy/mcp/kustomize/README.md)
* [Development notes](docs/development/README.md)

## Current Development Notes

* This is a monorepo containing agents, MCP servers, hosting configuration, and deployment manifests.
* Development is currently Windows-first, using PowerShell and VS Code.
* Individual modules may use different dependency versions. Check each module's `requirements.txt`, `Dockerfile`, or local README before running it.
* Local development currently focuses on Kubernetes/k3d, OPA-backed MCP authorization, Ollama-hosted models, Open WebUI, and MongoDB for knowledge-base style storage.
