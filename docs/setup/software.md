# External Software Prerequisites

Install these tools before running the local development stack.

## Required

* [Docker Desktop](https://www.docker.com/products/docker-desktop/) - Runs local containers for AI hosting, databases, and test services.
* [Python](https://www.python.org/downloads/) - Runs agents and MCP servers.
* [Git](https://git-scm.com/downloads) - Clones and manages the repository.
* [Visual Studio Code](https://code.visualstudio.com/) - Recommended editor for local development.
* [PowerShell](https://learn.microsoft.com/powershell/) - Shell used by the current Windows setup instructions.

## Kubernetes Development

* [kubectl](https://kubernetes.io/docs/tasks/tools/) - Kubernetes CLI.
* [k3d](https://k3d.io/) - Runs a local Kubernetes cluster inside Docker.
* [Kustomize](https://kustomize.io/) - Manages Kubernetes manifests and overlays.
* [Chocolatey](https://chocolatey.org/install) - Optional Windows package manager for installing tools.

## AI Hosting and Workflow Tools

* [Ollama](https://ollama.com/) - Hosts local LLM models.
* [Open WebUI](https://openwebui.com/) - Browser chat UI connected to Ollama.
* [n8n](https://n8n.io/) - Workflow automation for chat, webhook, and integration flows.

## MCP Tools

* [Model Context Protocol](https://modelcontextprotocol.io/) - Protocol used by MCP servers.
* [Node.js](https://nodejs.org/) - Needed for tools such as the MCP Inspector.
* [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector) - Used to inspect MCP server endpoints during development.

## Database

* [MongoDB](https://www.mongodb.com/docs/manual/installation/) - Current local database option for knowledge-base style document storage.
* [MongoDB Docker image](https://hub.docker.com/_/mongo) - Recommended local development option.
