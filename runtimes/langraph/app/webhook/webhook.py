from __future__ import annotations

from typing import Any

from app.agents.action_agent import invoke_action_agent
from app.config.logger import get_logger


logger = get_logger(__name__)


def build_webhook_prompt(request: dict[str, Any]) -> str:
    invoking_system_type = str(
        request.get("invoking_system_type")
        or request.get("system_type")
        or request.get("source")
        or "external"
    ).strip()
    message = str(request.get("message") or request.get("prompt") or "").strip()
    details = request.get("details") or request.get("payload") or request.get("json")

    if message and details is not None:
        return f"Source system: {invoking_system_type}\nMessage: {message}\nDetails: {details}"
    if message:
        return f"Source system: {invoking_system_type}\nMessage: {message}"
    if details is not None:
        return f"Source system: {invoking_system_type}\nDetails: {details}"
    return ""


def validate_webhook_request(request: dict[str, Any]) -> tuple[bool, str]:
    """Dummy approval gate for webhook payload shape.

    OPA tool authorization is enforced by the MCP tool gateway. This gate keeps
    webhook payloads within the current accepted local contract before the
    action agent is scheduled.
    """
    source = (
        request.get("invoking_system_type")
        or request.get("system_type")
        or request.get("source")
    )
    if not isinstance(source, str) or not source.strip():
        return False, "source, system_type, or invoking_system_type is required"

    message = request.get("message")
    prompt = request.get("prompt")
    has_message = isinstance(message, str) and bool(message.strip())
    has_prompt = isinstance(prompt, str) and bool(prompt.strip())
    if not has_message and not has_prompt:
        return False, "message or prompt must be a non-empty string"

    thread_id = request.get("thread_id")
    if thread_id is not None and not isinstance(thread_id, str):
        return False, "thread_id must be a string when provided"

    return True, "approved"


async def run_webhook_action(prompt: str, thread_id: str) -> None:
    try:
        await invoke_action_agent(prompt=prompt, thread_id=thread_id)
        logger.info("Webhook action completed for thread_id='%s'", thread_id)
    except Exception:
        logger.exception("Webhook action failed for thread_id='%s'", thread_id)
