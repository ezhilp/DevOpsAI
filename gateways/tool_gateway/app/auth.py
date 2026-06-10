from __future__ import annotations

from typing import Any

import jwt
from fastapi import HTTPException, status

from app.config import DEVOPSAI_TOOL_JWT_SIGNING_KEY
from app.logger import get_logger
from app.models import TokenContext


logger = get_logger(__name__)


def extract_bearer_token(authorization: str | None) -> str:
    logger.info("Entering extract_bearer_token")
    if not authorization:
        logger.info("Exiting extract_bearer_token")
        return ""
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        logger.error("Authorization header does not use Bearer scheme")
        logger.info("Exiting extract_bearer_token")
        return ""
    bearer_token = token.strip()
    logger.info("Exiting extract_bearer_token")
    return bearer_token


def normalize_groups(groups: Any) -> list[str]:
    logger.info("Entering normalize_groups")
    if isinstance(groups, list | tuple):
        normalized_groups = [str(group) for group in groups if str(group).strip()]
        logger.info("Exiting normalize_groups")
        return normalized_groups
    if isinstance(groups, str) and groups.strip():
        logger.info("Exiting normalize_groups")
        return [groups.strip()]
    logger.info("Exiting normalize_groups")
    return []


def decode_tool_token(token: str) -> TokenContext:
    logger.info("Entering decode_tool_token")
    if not DEVOPSAI_TOOL_JWT_SIGNING_KEY:
        logger.error("Tool JWT signing key is not configured")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DEVOPSAI_TOOL_JWT_SIGNING_KEY is not configured",
        )

    try:
        claims = jwt.decode(
            token,
            DEVOPSAI_TOOL_JWT_SIGNING_KEY,
            algorithms=["HS256"],
            audience="mcp-tools",
            issuer="devopsai",
        )
    except jwt.PyJWTError as exc:
        logger.error("Tool JWT validation failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid tool JWT: {exc}",
        ) from exc

    missing = [field for field in ("sub", "email", "agent_id") if not claims.get(field)]
    if missing:
        logger.error("Tool JWT missing required claims: %s", ", ".join(missing))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Tool JWT missing required claims: {', '.join(missing)}",
        )

    token_context = TokenContext(
        sub=str(claims["sub"]),
        email=str(claims["email"]),
        groups=normalize_groups(claims.get("groups")),
        name=claims.get("name"),
        role=claims.get("role"),
        agent_id=str(claims["agent_id"]),
    )
    logger.info("Exiting decode_tool_token")
    return token_context
