from __future__ import annotations

import time

import jwt
import pytest
from fastapi import HTTPException

from app.auth import decode_tool_token, extract_bearer_token, normalize_groups


TEST_SIGNING_KEY = "test-signing-key-with-at-least-32-bytes"


def make_token(secret: str, **claims: object) -> str:
    now = int(time.time())
    payload = {
        "sub": "user-1",
        "email": "user@example.com",
        "groups": ["platform"],
        "role": "operator",
        "agent_id": "agent-1",
        "iss": "devopsai",
        "aud": "mcp-tools",
        "iat": now,
        "exp": now + 300,
    }
    payload.update(claims)
    return jwt.encode(payload, secret, algorithm="HS256")


def test_extract_bearer_token() -> None:
    assert extract_bearer_token("Bearer abc") == "abc"
    assert extract_bearer_token("bearer abc") == "abc"
    assert extract_bearer_token("Basic abc") == ""
    assert extract_bearer_token(None) == ""


def test_normalize_groups() -> None:
    assert normalize_groups(["a", "", 2]) == ["a", "2"]
    assert normalize_groups("admins") == ["admins"]
    assert normalize_groups(None) == []


def test_decode_tool_token_accepts_valid_claims(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.auth.DEVOPSAI_TOOL_JWT_SIGNING_KEY", TEST_SIGNING_KEY)

    context = decode_tool_token(make_token(TEST_SIGNING_KEY))

    assert context.email == "user@example.com"
    assert context.agent_id == "agent-1"
    assert context.groups == ["platform"]


def test_decode_tool_token_rejects_missing_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.auth.DEVOPSAI_TOOL_JWT_SIGNING_KEY", "")

    with pytest.raises(HTTPException) as exc:
        decode_tool_token("token")

    assert exc.value.status_code == 503


def test_decode_tool_token_rejects_invalid_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.auth.DEVOPSAI_TOOL_JWT_SIGNING_KEY", TEST_SIGNING_KEY)

    with pytest.raises(HTTPException) as exc:
        decode_tool_token("not-a-jwt")

    assert exc.value.status_code == 401
