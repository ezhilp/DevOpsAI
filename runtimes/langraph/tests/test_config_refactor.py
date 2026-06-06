from __future__ import annotations

import importlib

from fastapi import HTTPException

from app.auth.security import (
    build_user_context,
    create_tool_auth_jwt,
    decode_openwebui_user_jwt,
    extract_bearer_token,
    require_configured_token,
    require_openwebui_request,
)
from app.config.env import env_or_default


def test_env_or_default_handles_empty_and_escaped_newlines(monkeypatch):
    monkeypatch.setenv("EMPTY_SETTING", " ")
    monkeypatch.setenv("PROMPT_SETTING", "line one\\nline two")

    assert env_or_default("EMPTY_SETTING", "fallback") == "fallback"
    assert env_or_default("PROMPT_SETTING", "fallback") == "line one\nline two"


def test_runtime_config_reads_agent_metadata_from_env(monkeypatch):
    monkeypatch.setenv("RECURSION_LIMIT", "17")
    monkeypatch.setenv("MAX_CONCURRENCY", "2")
    monkeypatch.setenv("TAGS", "incident, k8s, ")
    monkeypatch.setenv("METADATA_ENV", "test")
    monkeypatch.setenv("METADATA_CLUSTER", "kind")
    monkeypatch.setenv("METADATA_OWNER", "platform")

    runtime = importlib.reload(importlib.import_module("app.config.runtime"))

    assert runtime.CONFIG == {
        "recursion_limit": 17,
        "max_concurrency": 2,
        "tags": ["incident", "k8s"],
        "metadata": {
            "environment": "test",
            "cluster": "kind",
            "owner": "platform",
        },
    }


def test_prompt_config_uses_file_based_prompt_module_with_env_override(monkeypatch):
    monkeypatch.setenv("SUPERVISOR_SYSTEM_PROMPT", "route\\nnow")

    prompts = importlib.reload(importlib.import_module("app.config.prompts"))

    assert prompts.SUPERVISOR_SYSTEM_PROMPT == "route\nnow"
    assert "read-only Kubernetes tools" in prompts.REASONING_SYSTEM_PROMPT


def test_reasoning_prompt_env_override_keeps_required_tool_use_instruction(monkeypatch):
    monkeypatch.setenv("REASONING_SYSTEM_PROMPT", "custom reasoning prompt")

    prompts = importlib.reload(importlib.import_module("app.config.prompts"))

    assert prompts.REASONING_SYSTEM_PROMPT.startswith("custom reasoning prompt")
    assert "call the matching read-only tool before answering" in prompts.REASONING_SYSTEM_PROMPT
    assert "Never answer with an example tool command" in prompts.REASONING_SYSTEM_PROMPT


def test_mcp_token_lookup_uses_agent_specific_env_vars(monkeypatch):
    monkeypatch.setenv("REASONING_AGENT_MCP_BEARER_TOKEN", "read-token")
    monkeypatch.setenv("ACTION_AGENT_MCP_BEARER_TOKEN", "action-token")

    mcp = importlib.reload(importlib.import_module("app.config.mcp"))

    assert mcp.get_agent_mcp_bearer_token(mcp.REASONING_AGENT_V1) == "read-token"
    assert mcp.get_agent_mcp_bearer_token(mcp.ACTION_AGENT_V1) == "action-token"
    assert mcp.get_agent_mcp_bearer_token("UNKNOWN") == ""


def test_auth_package_extracts_and_requires_bearer_token():
    assert extract_bearer_token("Bearer expected") == "expected"
    assert extract_bearer_token("Basic expected") == ""

    require_configured_token(
        expected_token="expected",
        authorization="Bearer expected",
        auth_name="TOKEN",
    )


def test_auth_package_rejects_missing_or_invalid_token():
    try:
        require_configured_token(
            expected_token="",
            authorization="Bearer expected",
            auth_name="TOKEN",
        )
    except HTTPException as exc:
        assert exc.status_code == 503
    else:
        raise AssertionError("expected missing config to raise")

    try:
        require_configured_token(
            expected_token="expected",
            authorization="Bearer wrong",
            auth_name="TOKEN",
        )
    except HTTPException as exc:
        assert exc.status_code == 401
    else:
        raise AssertionError("expected invalid token to raise")


def test_openwebui_user_jwt_decoder_accepts_valid_token(monkeypatch):
    import time

    import jwt
    import app.auth.security as security

    signing_key = "test-signing-key-with-at-least-32-bytes"
    monkeypatch.setattr(security, "DEVOPSAI_JWT_SIGNING_KEY", signing_key)
    token = jwt.encode(
        {
            "sub": "user@example.test",
            "email": "user@example.test",
            "iss": "openwebui",
            "aud": "devopsai",
            "iat": int(time.time()),
            "exp": int(time.time()) + 300,
        },
        signing_key,
        algorithm="HS256",
    )

    claims = decode_openwebui_user_jwt(token)

    assert claims["sub"] == "user@example.test"
    assert claims["aud"] == "devopsai"


def test_openwebui_user_jwt_decoder_rejects_missing_or_invalid_token(monkeypatch):
    import app.auth.security as security

    monkeypatch.setattr(security, "DEVOPSAI_JWT_SIGNING_KEY", "test-signing-key")

    try:
        decode_openwebui_user_jwt(None)
    except HTTPException as exc:
        assert exc.status_code == 401
    else:
        raise AssertionError("expected missing JWT to raise")

    try:
        decode_openwebui_user_jwt("not-a-jwt")
    except HTTPException as exc:
        assert exc.status_code == 401
    else:
        raise AssertionError("expected invalid JWT to raise")


def test_openwebui_request_can_skip_user_jwt_validation(monkeypatch):
    import app.auth.security as security

    monkeypatch.setattr(security, "OPEN_WEBUI_API_KEY", "test-token")
    monkeypatch.setattr(security, "VALIDATE_OPENWEBUI_USER_JWT", False)

    user_context = require_openwebui_request(
        authorization="Bearer test-token",
        x_devopsai_user_jwt=None,
    )

    assert user_context == {
        "sub": "anonymous",
        "email": "",
        "groups": [],
        "name": None,
        "role": None,
    }


def test_openwebui_request_decodes_unverified_claims_when_validation_disabled(monkeypatch):
    import jwt
    import app.auth.security as security

    token = jwt.encode(
        {
            "sub": "user@example.test",
            "email": "user@example.test",
            "groups": ["platform"],
        },
        "untrusted-key-with-at-least-32-bytes",
        algorithm="HS256",
    )
    monkeypatch.setattr(security, "OPEN_WEBUI_API_KEY", "test-token")
    monkeypatch.setattr(security, "VALIDATE_OPENWEBUI_USER_JWT", False)

    user_context = require_openwebui_request(
        authorization="Bearer test-token",
        x_devopsai_user_jwt=token,
    )

    assert user_context["email"] == "user@example.test"
    assert user_context["groups"] == ["platform"]


def test_build_user_context_extracts_email_and_groups():
    assert build_user_context(
        {
            "sub": "user@example.test",
            "email": "user@example.test",
            "groups": ["platform", "admins"],
            "name": "User",
            "role": "admin",
        }
    ) == {
        "sub": "user@example.test",
        "email": "user@example.test",
        "groups": ["platform", "admins"],
        "name": "User",
        "role": "admin",
    }


def test_tool_auth_jwt_uses_distinct_tool_audience_and_agent_claims(monkeypatch):
    import jwt
    import app.auth.security as security

    signing_key = "tool-signing-key-with-at-least-32-bytes"
    monkeypatch.setattr(security, "DEVOPSAI_TOOL_JWT_SIGNING_KEY", signing_key)
    monkeypatch.setattr(security, "DEVOPSAI_TOOL_JWT_TTL_SECONDS", 60)

    token = create_tool_auth_jwt(
        agent_id="REASONING_AGENT_V1",
        user_context={
            "sub": "user@example.test",
            "email": "user@example.test",
            "groups": ["platform"],
        },
    )
    claims = jwt.decode(
        token,
        signing_key,
        algorithms=["HS256"],
        audience="mcp-tools",
        issuer="devopsai",
    )

    assert claims["sub"] == "user@example.test"
    assert claims["email"] == "user@example.test"
    assert claims["groups"] == ["platform"]
    assert claims["agent_id"] == "REASONING_AGENT_V1"
