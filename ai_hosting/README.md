# Tools need to be hosted for Devlopement and Production
## Tools
* [Ollama](https://ollama.com/) - Hosts the LLM models
* [Open WebUI](https://openwebui.com/) - UI which connects to LLM
* [n8n](https://n8n.io/) - AI workworkflow which connects to variaous sources

## LLM model import
* Download LLM models in ollama `docker exec -it ollama ollama pull <MODEL_NAME>
* Few models list
    * qwen2.5-coder:1.5b
    * qwen2.5-coder:3b
    * qwen3.5:4b
    * llama3.2:3b

## Check enpoints
* Ollama - 127.0.0.1:11434
* Open WebUI - 127.0.0.1:3000
* n8n - 127.0.0.1:5678

## Check Ollama models
* Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/generate" -Method Post -ContentType "application/json" -Body '{"model":"qwen2.5-coder:1.5b","prompt":"Tell a joke","stream":false}'