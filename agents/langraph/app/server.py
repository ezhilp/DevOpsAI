from __future__ import annotations

import time
from typing import Any

from fastapi import FastAPI, Header, HTTPException

from app.app import DEFAULT_THREAD_ID, call_agent
from app.config import OPEN_WEBUI_API_KEY, WEBHOOK_TOKEN
from app.logger import get_logger


logger = get_logger(__name__)


app = FastAPI(
    title="Kubernetes Reasoning Agent",
    version="0.1.0",
)


def extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        return ""
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        return ""
    return token.strip()


def require_configured_token(
    *,
    expected_token: str,
    authorization: str | None,
    auth_name: str,
) -> None:
    if not expected_token:
        raise HTTPException(
            status_code=503,
            detail=f"{auth_name} is not configured",
        )

    if extract_bearer_token(authorization) != expected_token:
        raise HTTPException(
            status_code=401,
            detail="invalid bearer token",
        )


def get_prompt_from_messages(messages: list[dict[str, Any]]) -> str:
    for message in reversed(messages):
        if message.get("role") == "user":
            return str(message.get("content", "")).strip()
    return ""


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


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "agent_topology": {
            "supervisor": "routes prompts to sub-agents",
            "sub_agents": ["reasoning", "action"],
        },
        "tool_source": "mcp",
    }


@app.post("/reason")
async def reason(request: dict[str, Any]) -> dict[str, Any]:
    prompt = str(request.get("prompt", "")).strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = str(request.get("thread_id") or DEFAULT_THREAD_ID)
    try:
        return await call_agent(
            prompt,
            thread_id=thread_id,
        )
    except Exception as exc:
        logger.exception("Agent request failed")
        raise HTTPException(
            status_code=502,
            detail=f"Agent request failed while loading tools or invoking the model: {exc}",
        ) from exc


@app.post("/webhook")
async def webhook(
    request: dict[str, Any],
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    require_configured_token(
        expected_token=WEBHOOK_TOKEN,
        authorization=authorization,
        auth_name="WEBHOOK_TOKEN",
    )

    prompt = build_webhook_prompt(request)
    if not prompt:
        raise HTTPException(
            status_code=400,
            detail="message, prompt, details, payload, or json is required",
        )

    thread_id = str(request.get("thread_id") or DEFAULT_THREAD_ID)
    try:
        response = await call_agent(prompt, thread_id=thread_id)
    except Exception as exc:
        logger.exception("Webhook request failed")
        raise HTTPException(
            status_code=502,
            detail=f"Webhook request failed while loading tools or invoking the model: {exc}",
        ) from exc

    return {
        "status": "accepted",
        "invoking_system_type": request.get("invoking_system_type")
        or request.get("system_type")
        or request.get("source")
        or "external",
        **response,
    }


@app.post("/open-webui/chat")
async def open_webui_chat(
    request: dict[str, Any],
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    require_configured_token(
        expected_token=OPEN_WEBUI_API_KEY,
        authorization=authorization,
        auth_name="OPEN_WEBUI_API_KEY",
    )

    messages = request.get("messages")
    prompt = (
        get_prompt_from_messages(messages)
        if isinstance(messages, list)
        else str(request.get("prompt", "")).strip()
    )
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt or messages is required")

    thread_id = str(request.get("thread_id") or request.get("conversation_id") or DEFAULT_THREAD_ID)
    try:
        return await call_agent(prompt, thread_id=thread_id)
    except Exception as exc:
        logger.exception("Open WebUI request failed")
        raise HTTPException(
            status_code=502,
            detail=f"Open WebUI request failed while loading tools or invoking the model: {exc}",
        ) from exc


@app.get("/v1/models")
async def openai_models(
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    require_configured_token(
        expected_token=OPEN_WEBUI_API_KEY,
        authorization=authorization,
        auth_name="OPEN_WEBUI_API_KEY",
    )
    return {
        "object": "list",
        "data": [
            {
                "id": "devops-ai-k8s-agent",
                "object": "model",
                "created": 0,
                "owned_by": "devops-ai",
            }
        ],
    }


@app.post("/v1/chat/completions")
async def openai_chat_completions(
    request: dict[str, Any],
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    require_configured_token(
        expected_token=OPEN_WEBUI_API_KEY,
        authorization=authorization,
        auth_name="OPEN_WEBUI_API_KEY",
    )

    messages = request.get("messages")
    if not isinstance(messages, list):
        raise HTTPException(status_code=400, detail="messages is required")

    prompt = get_prompt_from_messages(messages)
    if not prompt:
        raise HTTPException(status_code=400, detail="a user message is required")

    thread_id = str(request.get("thread_id") or request.get("conversation_id") or DEFAULT_THREAD_ID)
    try:
        response = await call_agent(prompt, thread_id=thread_id)
    except Exception as exc:
        logger.exception("OpenAI-compatible request failed")
        raise HTTPException(
            status_code=502,
            detail=f"OpenAI-compatible request failed while loading tools or invoking the model: {exc}",
        ) from exc

    return {
        "id": f"chatcmpl-{int(time.time() * 1000)}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": request.get("model") or "devops-ai-k8s-agent",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": response["answer"],
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        },
        "metadata": {
            "route": response["route"],
            "thread_id": response["thread_id"],
            "elapsed_seconds": response["elapsed_seconds"],
        },
    }
