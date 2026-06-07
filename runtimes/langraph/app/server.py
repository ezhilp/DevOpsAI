from __future__ import annotations

import time
from typing import Any

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Response, status

from app.app import DEFAULT_THREAD_ID, call_agent
from app.auth import require_configured_token, require_openwebui_request
from app.config import OPENAI_API_KEY, WEBHOOK_TOKEN
from app.config.logger import get_logger
from app.webhook.webhook import (
    build_webhook_prompt,
    run_webhook_action,
    validate_webhook_request,
)


logger = get_logger(__name__)

LOCAL_TEST_UI_USER_CONTEXT = {
    "sub": "local-test-ui",
    "email": "",
    "groups": [],
    "name": "Local Test UI",
    "role": "test-tool",
}


app = FastAPI(
    title="Kubernetes Reasoning Agent",
    version="0.1.0",
)


def get_prompt_from_messages(messages: list[dict[str, Any]]) -> str:
    for message in reversed(messages):
        if message.get("role") == "user":
            return str(message.get("content", "")).strip()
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


@app.post("/webhook")
async def webhook(
    request: dict[str, Any],
    background_tasks: BackgroundTasks,
    authorization: str | None = Header(default=None),
) -> Response:
    require_configured_token(
        expected_token=WEBHOOK_TOKEN,
        authorization=authorization,
        auth_name="WEBHOOK_TOKEN",
    )

    approved, reason = validate_webhook_request(request)
    if not approved:
        logger.warning(
            "Rejected webhook payload before agent call: reason='%s', payload=%s",
            reason,
            request,
        )
        return Response(status_code=status.HTTP_202_ACCEPTED)

    prompt = build_webhook_prompt(request)
    thread_id = str(request.get("thread_id") or DEFAULT_THREAD_ID)
    background_tasks.add_task(run_webhook_action, prompt, thread_id)
    return Response(status_code=status.HTTP_202_ACCEPTED)


@app.post("/open-webui/chat")
async def open_webui_chat(
    request: dict[str, Any],
    authorization: str | None = Header(default=None),
    x_devopsai_user_jwt: str | None = Header(default=None),
) -> dict[str, Any]:
    user_context = (
        require_openwebui_request(
            authorization=authorization,
            x_devopsai_user_jwt=x_devopsai_user_jwt,
        )
        if authorization or x_devopsai_user_jwt
        else LOCAL_TEST_UI_USER_CONTEXT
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
        logger.info("Open WebUI chat request accepted for user='%s'", user_context.get("sub"))
        return await call_agent(
            prompt,
            thread_id=thread_id,
            user_context=user_context,
        )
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
        expected_token=OPENAI_API_KEY or "",
        authorization=authorization,
        auth_name="OPENAI_API_KEY",
    )
    logger.info("OpenAI-compatible models request accepted")
    return {
        "object": "list",
        "data": [
            {
                "id": "devopsai-supervisor",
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
    x_devopsai_user_jwt: str | None = Header(default=None),
) -> dict[str, Any]:
    user_context = require_openwebui_request(
        authorization=authorization,
        x_devopsai_user_jwt=x_devopsai_user_jwt,
    )

    messages = request.get("messages")
    if not isinstance(messages, list):
        raise HTTPException(status_code=400, detail="messages is required")

    prompt = get_prompt_from_messages(messages)
    if not prompt:
        raise HTTPException(status_code=400, detail="a user message is required")

    thread_id = str(request.get("thread_id") or request.get("conversation_id") or DEFAULT_THREAD_ID)
    try:
        logger.info("OpenAI-compatible chat request accepted for user='%s'", user_context.get("sub"))
        response = await call_agent(
            prompt,
            thread_id=thread_id,
            user_context=user_context,
        )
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
        "model": request.get("model") or "devopsai-supervisor",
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
