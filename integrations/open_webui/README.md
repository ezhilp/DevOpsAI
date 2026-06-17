# OpenWebUI Integration

This folder contains the local OpenWebUI compose file and the DevOpsAI Pipe
function used to forward chat requests to the LangGraph runtime.

## Files

- `docker-compose.yaml`: starts OpenWebUI and points its OpenAI-compatible API
  configuration at the LangGraph runtime.
- `open_webui.py`: OpenWebUI Pipe function that signs `X-DevOpsAI-User-JWT` and
  forwards chat requests to DevOpsAI.
- `tests/`: unit tests for the Pipe helper behavior.

## Run

From this folder:

```powershell
docker compose --env-file ..\..\runtimes\langraph\.env up -d
```

Open WebUI listens on `http://127.0.0.1:4000`.

## Configure The Pipe

In OpenWebUI, create a new function and paste the contents of `open_webui.py`.
Enable the function, then select the DevOpsAI model in chat.
