# AI Hosting

This folder contains the local Docker Compose setup for DevOpsAI AI hosting tools.

See [../docs/setup/ai-hosting.md](../docs/setup/ai-hosting.md) for full setup instructions.

## Included Tools

* [Ollama](https://ollama.com/) - Local LLM model hosting.
* [Open WebUI](https://openwebui.com/) - Chat UI connected to local models.
* [n8n](https://n8n.io/) - Workflow automation for chat, webhook, and integration flows.

## Start

```powershell
docker compose --env-file ..\agents\langraph\.env up -d
```

## Endpoints

* Ollama: `http://127.0.0.1:11434`
* Open WebUI: `http://127.0.0.1:4000`
* n8n: `http://127.0.0.1:5678`

Open WebUI is configured as an OpenAI-compatible client for the LangGraph agent at `http://host.docker.internal:9000/v1`. Ollama discovery is disabled in Open WebUI so the model picker lists the LangGraph agent model instead of local Ollama models.

## Create the DevOpsAI Pipe in Open WebUI

Use `open_webui.py` in this folder to create the DevOpsAI Pipe function:

1. Open Open WebUI at `http://127.0.0.1:4000`.
2. Click your user name in the lower-left corner.
3. Open **Admin Panel**.
4. Go to **Functions**.
5. Click **New Function**.
6. Copy the full contents of `open_webui.py` into the function editor.
7. Save the function.
8. Enable the function.
9. Return to chat and select the **DevOpsAI** model.

The pipe forwards chat requests to the LangGraph agent and adds the `X-DevOpsAI-User-JWT` header required by DevOpsAI chat endpoints.

## Pull a Model

```powershell
docker exec -it ollama ollama pull qwen2.5-coder:1.5b
```
