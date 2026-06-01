# Kubernetes Agent Chat UI

Small Python 3.12 web UI for `agents/k8s-reasoning-agent`.

## Run

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

The agent URL can be changed from the UI. It is saved in browser localStorage
and reused for health checks and chat requests.

Set `AGENT_API_URL` only when you want to change the default value shown at startup.

```powershell
$env:AGENT_API_URL = "http://localhost:8010"
python app.py
```
