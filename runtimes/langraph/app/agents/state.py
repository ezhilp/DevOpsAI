from __future__ import annotations

from typing import Any, Literal, TypedDict


Route = Literal["reasoning", "action"]


class SupervisorState(TypedDict, total=False):
    prompt: str
    thread_id: str
    user_context: dict[str, Any]
    route: Route
    result: dict[str, Any]
    answer: str
