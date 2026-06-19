from __future__ import annotations

import time
import asyncio
from types import SimpleNamespace

import jwt
import pytest

from app.server import (
    action_scale_deployment,
    mcp,
    read_get_resource_details,
)


TEST_SIGNING_KEY = "test-signing-key-with-at-least-32-bytes"


def make_token(secret: str, role: str = "operator") -> str:
    now = int(time.time())
    return jwt.encode(
        {
            "sub": "user-1",
            "email": "user@example.com",
            "groups": ["platform"],
            "name": "User One",
            "role": role,
            "agent_id": "agent-1",
            "iss": "devopsai",
            "aud": "mcp-tools",
            "iat": now,
            "exp": now + 300,
        },
        secret,
        algorithm="HS256",
    )


def fake_ctx(authorization: str | None = "Bearer token") -> object:
    headers: dict[str, str] = {}
    if authorization is not None:
        headers["Authorization"] = authorization
    request = SimpleNamespace(headers=headers)
    return SimpleNamespace(request_context=SimpleNamespace(request=request))


@pytest.fixture(autouse=True)
def configure_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.auth.DEVOPSAI_TOOL_JWT_SIGNING_KEY", TEST_SIGNING_KEY)
    monkeypatch.setattr("app.server.PROCESS_TOOL_CONTEXT", True)


def test_mcp_tools_are_registered_with_original_parameters() -> None:
    tools = mcp._tool_manager._tools

    assert set(tools) == {
        "read_get_resource_details",
        "read_list_supported_resource_types",
        "action_scale_deployment",
        "action_rollout_restart",
        "admin_delete_resource",
        "admin_patch_resource",
    }
    assert set(tools["action_scale_deployment"].parameters["properties"]) == {
        "namespace",
        "deployment_name",
        "replica_count",
        "cluster_id",
    }
    assert tools["action_scale_deployment"].parameters["required"] == [
        "namespace",
        "deployment_name",
        "replica_count",
    ]
    assert "ctx" not in tools["action_scale_deployment"].parameters["properties"]


def test_tool_wrapper_requires_authorization_header() -> None:
    with pytest.raises(ValueError, match="Missing Authorization"):
        asyncio.run(
            read_get_resource_details(
                resource_type="pod",
                name="api",
                ctx=fake_ctx(None),
            )
        )


def test_tool_wrapper_invokes_gateway_with_original_parameters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    async def fake_authorize_and_invoke_tool(**kwargs: object) -> dict[str, object]:
        captured.update(kwargs)
        return {"ok": True}

    monkeypatch.setattr(
        "app.server.authorize_and_invoke_tool",
        fake_authorize_and_invoke_tool,
    )

    token = make_token(TEST_SIGNING_KEY)
    result = asyncio.run(
        action_scale_deployment(
            namespace="default",
            deployment_name="api",
            replica_count=3,
            ctx=fake_ctx(f"Bearer {token}"),
        )
    )

    assert result == {"ok": True}
    assert captured["tool_name"] == "action_scale_deployment"
    assert captured["parameters"] == {
        "namespace": "default",
        "deployment_name": "api",
        "replica_count": 3,
        "cluster_id": None,
    }
    assert captured["authorization_header"] == f"Bearer {token}"


def test_tool_wrapper_skips_context_processing_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    async def fake_invoke_tool(**kwargs: object) -> dict[str, object]:
        captured.update(kwargs)
        return {"ok": True}

    def fail_decode_token(*args: object, **kwargs: object) -> None:
        raise AssertionError("JWT decoding should be skipped")

    async def fail_authorize_and_invoke_tool(*args: object, **kwargs: object) -> None:
        raise AssertionError("OPA authorization should be skipped")

    monkeypatch.setattr("app.server.PROCESS_TOOL_CONTEXT", False)
    monkeypatch.setattr("app.server.decode_tool_token", fail_decode_token)
    monkeypatch.setattr(
        "app.server.authorize_and_invoke_tool",
        fail_authorize_and_invoke_tool,
    )
    monkeypatch.setattr("app.server.invoke_tool", fake_invoke_tool)

    result = asyncio.run(
        read_get_resource_details(
            resource_type="pod",
            name="api",
            ctx=fake_ctx(None),
        )
    )

    assert result == {"ok": True}
    assert captured["tool_name"] == "read_get_resource_details"
    assert captured["parameters"] == {
        "resource_type": "pod",
        "name": "api",
        "namespace": None,
        "cluster_id": None,
    }
    assert captured["authorization_header"] is None
