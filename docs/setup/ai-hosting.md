# AI Hosting Setup

Local AI hosting integrations are under `integrations/`.

It currently starts:

* [Ollama](https://ollama.com/) from `integrations/ollama` for local LLM hosting.
* [Open WebUI](https://openwebui.com/) from `integrations/open_webui` for chat access.

## Start Services

```powershell
cd integrations\ollama
docker compose --env-file ..\..\runtimes\langraph\.env up -d

cd ..\open_webui
docker compose --env-file ..\..\runtimes\langraph\.env up -d
```

## Check Endpoints

| Tool | URL |
| --- | --- |
| Ollama | `http://127.0.0.1:11434` |
| Open WebUI | `http://127.0.0.1:4000` |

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

Open WebUI runs on `http://127.0.0.1:4000` and should use Ollama at `http://ollama:11434` when both services run inside the same Docker Compose network.

If running Open WebUI outside Docker, use `http://127.0.0.1:11434`.

Authentication and production security hardening are deployment concerns. Do not
expose these local services directly to untrusted networks.
