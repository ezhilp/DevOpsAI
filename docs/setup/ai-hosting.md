# AI Hosting Setup

Local AI hosting is defined in `ai_hosting/docker-compose.yaml`.

It currently starts:

* [Ollama](https://ollama.com/) for local LLM hosting.
* [Open WebUI](https://openwebui.com/) for chat access.
* [n8n](https://n8n.io/) for workflow automation, webhook handling, and integration flows.

## Start Services

```powershell
cd ai_hosting
docker compose up -d
```

## Check Endpoints

| Tool | URL |
| --- | --- |
| Ollama | `http://127.0.0.1:11434` |
| Open WebUI | `http://127.0.0.1:3000` |
| n8n | `http://127.0.0.1:5678` |

## Pull a Local Model

```powershell
docker exec -it ollama ollama pull qwen2.5-coder:1.5b
```

Other useful small local models:

* `qwen2.5-coder:1.5b`
* `qwen2.5:7b`
* `qwen2.5-coder:7b`
* `nomic-embed-text`
* `llama3.2:3b`

Check available models in [Ollama's model library](https://ollama.com/library).

## Recommended models

* Tool-calling agent/RCA  -> qwen2.5:7b or llama3.1:8b or llama3.2:3b
* Code/YAML/Terraform     -> qwen2.5-coder:7b
* RAG embeddings          -> nomic-embed-text

## Test Ollama

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:11434/api/generate" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"model":"qwen2.5-coder:1.5b","prompt":"Explain what DevOpsAI should do in one sentence.","stream":false}'
```

## Connect Open WebUI to Ollama

Open WebUI runs on `http://127.0.0.1:3000` and should use Ollama at `http://ollama:11434` when both services run inside the same Docker Compose network.

If running Open WebUI outside Docker, use `http://127.0.0.1:11434`.

## n8n Usage

Use n8n for:

* Chat and webhook entry points.
* Routing automation events into agent services.
* Calling MCP-backed APIs or agent APIs.
* Connecting future integrations such as ticketing, monitoring, cloud, and on-premise systems.

Authentication and production security hardening are later-stage work. Do not expose these local services directly to untrusted networks.
