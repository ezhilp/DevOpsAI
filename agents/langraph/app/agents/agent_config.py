from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.config import CONFIG


def build_agent_config(thread_id: str, agent_name: str) -> dict[str, Any]:
    agent_config = deepcopy(CONFIG)
    agent_config["configurable"] = {
        "thread_id": f"{thread_id}:{agent_name}",
    }
    return agent_config
