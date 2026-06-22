from __future__ import annotations

import time
from typing import Any

import jwt
from fastapi import HTTPException

from app.config import (
    DEVOPSAI_JWT_SIGNING_KEY,
    DEVOPSAI_TOOL_JWT_SIGNING_KEY,
    DEVOPSAI_TOOL_JWT_TTL_SECONDS,
    OPENAI_API_KEY,
    VALIDATE_OPENWEBUI_USER_JWT,
    VALIDATE_OPENWEBUI_API_KEY,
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


def decode_openwebui_user_jwt(
    user_jwt: str | None,
    *,
    validate_signature: bool = True,
) -> dict[str, Any]:
    if not user_jwt:
        raise HTTPException(status_code=401, detail="Missing X-DevOpsAI-User-JWT")

    if validate_signature and not DEVOPSAI_JWT_SIGNING_KEY:
        raise HTTPException(status_code=500, detail="DEVOPSAI_JWT_SIGNING_KEY is not configured")

    try:
        if not validate_signature:
            return jwt.decode(
                user_jwt,
                options={
                    "verify_signature": False,
                    "verify_aud": False,
                    "verify_iss": False,
                },
            )
        return jwt.decode(
            user_jwt,
            DEVOPSAI_JWT_SIGNING_KEY,
            algorithms=["HS256"],
            audience="devopsai",
            issuer="openwebui",
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail=f"Invalid user JWT: {exc}") from exc


def normalize_groups(groups: Any) -> list[str]:
    if isinstance(groups, list):
        return [str(group) for group in groups if str(group).strip()]
    if isinstance(groups, tuple):
        return [str(group) for group in groups if str(group).strip()]
    if isinstance(groups, str) and groups.strip():
        return [groups.strip()]
    return []


def build_user_context(user_claims: dict[str, Any] | None) -> dict[str, Any]:
    claims = user_claims or {}
    email = str(claims.get("email") or claims.get("sub") or "").strip()
    groups = normalize_groups(claims.get("groups") or claims.get("group_ids"))
    return {
        "sub": str(claims.get("sub") or email or "anonymous"),
        "email": email,
        "groups": groups,
        "name": claims.get("name"),
        "role": claims.get("role"),
    }


def validate_openwebui_user_session(user_context: dict[str, Any]) -> None:
    """Local user-session validation hook.

    OPA tool authorization is enforced by the MCP tool gateway. This hook is
    reserved for service-local user/session checks before a tool JWT is issued.
    """
    if user_context.get("blocked") is True:
        raise HTTPException(status_code=403, detail="OpenWebUI user session is not authorized")


def require_openwebui_request(
    *,
    authorization: str | None,
    x_devopsai_user_jwt: str | None,
) -> dict[str, Any]:
    if VALIDATE_OPENWEBUI_API_KEY:
        require_configured_token(
            expected_token=OPENAI_API_KEY or "",
            authorization=authorization,
            auth_name="OPENAI_API_KEY",
        )
    if VALIDATE_OPENWEBUI_USER_JWT:
        user_claims = decode_openwebui_user_jwt(x_devopsai_user_jwt)
    elif x_devopsai_user_jwt:
        user_claims = decode_openwebui_user_jwt(
            x_devopsai_user_jwt,
            validate_signature=False,
        )
    else:
        user_claims = {}

    user_context = build_user_context(user_claims)
    validate_openwebui_user_session(user_context)
    return user_context


def create_tool_auth_jwt(
    *,
    agent_id: str,
    user_context: dict[str, Any] | None,
) -> str:
    if not DEVOPSAI_TOOL_JWT_SIGNING_KEY:
        raise HTTPException(status_code=500, detail="DEVOPSAI_TOOL_JWT_SIGNING_KEY is not configured")

    context = build_user_context(user_context)
    now = int(time.time())
    return jwt.encode(
        {
            "sub": context["sub"],
            "email": context["email"],
            "groups": context["groups"],
            "name": context.get("name"),
            "role": context.get("role"),
            "agent_id": agent_id,
            "iss": "devopsai",
            "aud": "mcp-tools",
            "iat": now,
            "exp": now + DEVOPSAI_TOOL_JWT_TTL_SECONDS,
        },
        DEVOPSAI_TOOL_JWT_SIGNING_KEY,
        algorithm="HS256",
    )
