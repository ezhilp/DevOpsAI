from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.models import TokenContext
from app.services.tool_gateway import (
    DownstreamToolNotFoundError,
    _resolve_downstream_tool_name,
    authorize_and_invoke_tool,
    invoke_tool,
    resolve_tool,
)
from app.tool_registry import ToolDefinition


def token_context() -> TokenContext:
    return TokenContext(
        sub="user-1",
        email="user@example.com",
        groups=["platform"],
        role="operator",
        agent_id="agent-1",
    )


def test_resolve_tool_rejects_unknown_tool() -> None:
    with pytest.raises(HTTPException) as exc:
        resolve_tool("unknown")

    assert exc.value.status_code == 404


def test_downstream_tool_resolution_accepts_advertised_tool() -> None:
    async def list_tools() -> object:
        return SimpleNamespace(
            tools=[
                SimpleNamespace(name="read_get_resource_details"),
                SimpleNamespace(name="read_list_supported_resource_types"),
            ]
        )

    session = SimpleNamespace(list_tools=list_tools)
    tool = ToolDefinition(
        name="read_list_supported_resource_types",
        service_name="k8s-read",
        base_url="http://k8s-read:8000/mcp",
        name_prefix="",
        action="read",
        destructive=False,
    )

    assert asyncio.run(_resolve_downstream_tool_name(session, tool)) == tool.name


def test_downstream_tool_resolution_accepts_configured_prefix() -> None:
    async def list_tools() -> object:
        return SimpleNamespace(
            tools=[SimpleNamespace(name="k8s-read__read_list_supported_resource_types")]
        )

    session = SimpleNamespace(list_tools=list_tools)
    tool = ToolDefinition(
        name="read_list_supported_resource_types",
        service_name="k8s-read",
        base_url="http://mcp-jungle.local:8080/v0/groups/k8s-read/mcp",
        name_prefix="k8s-read__",
        action="read",
        destructive=False,
    )

    assert (
        asyncio.run(_resolve_downstream_tool_name(session, tool))
        == "k8s-read__read_list_supported_resource_types"
    )


def test_downstream_tool_resolution_reports_available_tools() -> None:
    async def list_tools() -> object:
        return SimpleNamespace(tools=[SimpleNamespace(name="read_get_resource_details")])

    session = SimpleNamespace(list_tools=list_tools)
    tool = ToolDefinition(
        name="read_list_supported_resource_types",
        service_name="k8s-read",
        base_url="http://k8s-read:8000/mcp",
        name_prefix="",
        action="read",
        destructive=False,
    )

    with pytest.raises(DownstreamToolNotFoundError) as exc:
        asyncio.run(_resolve_downstream_tool_name(session, tool))

    message = str(exc.value)
    assert "does not expose tool 'read_list_supported_resource_types'" in message
    assert "Available tools: read_get_resource_details" in message


def test_authorize_and_invoke_tool_denies_opa_rejection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_authorize_tool_call(**kwargs: object) -> object:
        from app.models import AuthorizationDecision

        return AuthorizationDecision(allowed=False, reason="not allowed")

    monkeypatch.setattr(
        "app.services.tool_gateway.authorize_tool_call",
        fake_authorize_tool_call,
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            authorize_and_invoke_tool(
                tool_name="read_get_resource_details",
                parameters={"resource_type": "pod", "name": "api"},
                token_context=token_context(),
                authorization_header="Bearer token",
            )
        )

    assert exc.value.status_code == 403
    assert exc.value.detail == "not allowed"


def test_authorize_and_invoke_tool_forwards_authorized_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_authorize_tool_call(**kwargs: object) -> object:
        from app.models import AuthorizationDecision

        return AuthorizationDecision(allowed=True)

    async def fake_invoke_tool_service(**kwargs: object) -> dict[str, object]:
        assert kwargs["parameters"] == {"resource_type": "pod", "name": "api"}
        assert kwargs["authorization_header"] == "Bearer token"
        return {"ok": True}

    monkeypatch.setattr(
        "app.services.tool_gateway.authorize_tool_call",
        fake_authorize_tool_call,
    )
    monkeypatch.setattr(
        "app.services.tool_gateway.invoke_tool_service",
        fake_invoke_tool_service,
    )

    result = asyncio.run(
        authorize_and_invoke_tool(
            tool_name="read_get_resource_details",
            parameters={"resource_type": "pod", "name": "api"},
            token_context=token_context(),
            authorization_header="Bearer token",
        )
    )

    assert result == {"ok": True}


def test_invoke_tool_forwards_without_authorization_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_invoke_tool_service(**kwargs: object) -> dict[str, object]:
        assert kwargs["parameters"] == {"resource_type": "pod", "name": "api"}
        assert kwargs["authorization_header"] is None
        return {"ok": True}

    monkeypatch.setattr(
        "app.services.tool_gateway.invoke_tool_service",
        fake_invoke_tool_service,
    )

    result = asyncio.run(
        invoke_tool(
            tool_name="read_get_resource_details",
            parameters={"resource_type": "pod", "name": "api"},
        )
    )

    assert result == {"ok": True}
