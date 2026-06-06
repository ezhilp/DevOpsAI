from __future__ import annotations

import os


WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN", "")
OPEN_WEBUI_API_KEY = os.getenv("OPEN_WEBUI_API_KEY", "")
DEVOPSAI_JWT_SIGNING_KEY = os.getenv("DEVOPSAI_JWT_SIGNING_KEY", "")
VALIDATE_OPENWEBUI_API_KEY = os.getenv("VALIDATE_OPENWEBUI_API_KEY", "true").lower() in {
    "1",
    "true",
    "yes",
    "on",
}
VALIDATE_OPENWEBUI_USER_JWT = os.getenv("VALIDATE_OPENWEBUI_USER_JWT", "true").lower() in {
    "1",
    "true",
    "yes",
    "on",
}
