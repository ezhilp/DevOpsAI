from __future__ import annotations

from fastapi import HTTPException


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
