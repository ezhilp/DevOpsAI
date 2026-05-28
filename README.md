# DevOpsAI

DevOpsAI is an agentic AI platform for reducing day-to-day DevOps support effort for development teams. The project is intended to interact through chat and webhooks, check an internal knowledge base, and use MCP servers to gather relevant operational details from sources such as Kubernetes, on-premise platforms, and cloud providers.

The goal is to help with developer support, environment checks, incident triage, and monitoring workflows by combining LLM reasoning with trusted operational data. OpenShift Container Platform (OCP) support and authentication/authorization are planned for later stages of the project.

## What It Does

DevOpsAI is designed to:

* Receive questions and events from chat tools, webhook workflows, and automation systems.
* Check a knowledge base for known runbooks, environment notes, troubleshooting steps, and support history.
* Use MCP servers to fetch live or near-live details from infrastructure sources.
* Reason over Kubernetes resources such as pods, services, ingress, deployments, and nodes.
* Connect with AI hosting tools such as Ollama, Open WebUI, and n8n for local development and workflow automation.
* Reduce repetitive DevOps work needed to support developers and monitor environments.

## Repository Layout

| Path | Purpose |
| --- | --- |
| `agents/` | AI agents and reasoning services. |
| `ai_hosting/` | Docker Compose setup for local AI tools such as Ollama, Open WebUI, and n8n. |
| `mcp/` | MCP servers that expose operational data to agents. |
| `kustomize/` | Kubernetes manifests and overlays for deployment. |
| `docs/setup/` | Centralized setup instructions for software, Python, AI hosting, database, cluster, and remote access. |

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

* [AI hosting compose file](ai_hosting/README.md)
* [MCP overview](mcp/README.md)
* [Kubernetes read MCP server](mcp/k8s-read/README.md)
* [Kustomize deployment docs](kustomize/docs/lifecycle.md)

## Current Development Notes

* This is a monorepo containing agents, MCP servers, hosting configuration, and deployment manifests.
* Development is currently Windows-first, using PowerShell and VS Code.
* Individual modules may use different dependency versions. Check each module's `requirements.txt`, `Dockerfile`, or local README before running it.
* Local development currently focuses on Kubernetes/k3d, Ollama-hosted models, Open WebUI, n8n workflows, and MongoDB for knowledge-base style storage.

## Later Stages

The following capabilities are planned but not expected to be complete in the current stage:

* OpenShift Container Platform (OCP) integrations.
* Authentication and authorization.
* Production-grade secret management.
* Expanded cloud-provider and on-premise MCP integrations.
