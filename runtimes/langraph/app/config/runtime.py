from __future__ import annotations

import os
from typing import Any


AGENT_THREAD_ID = os.getenv("AGENT_THREAD_ID", "local-devops-session-1")

CONFIG: dict[str, Any] = {
    "recursion_limit": int(os.getenv("RECURSION_LIMIT", "10")),
    "max_concurrency": int(os.getenv("MAX_CONCURRENCY", "4")),
    "tags": [
        tag.strip()
        for tag in os.getenv("TAGS", "").split(",")
        if tag.strip()
    ],
    "metadata": {
        "environment": os.getenv("METADATA_ENV", "dev"),
        "cluster": os.getenv("METADATA_CLUSTER", "local"),
        "owner": os.getenv("METADATA_OWNER", "unknown"),
    },
}
