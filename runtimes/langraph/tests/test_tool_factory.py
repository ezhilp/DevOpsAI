from __future__ import annotations

from typing import Any

import app.factory.tool_factory as tool_factory
import app.tools.tools as tools


class FakeMCPClient:
    calls: list[dict[str, dict[str, Any]]] = []

    def __init__(self, servers: dict[str, dict[str, Any]]) -> None:
        self.servers = servers
        self.calls.append(servers)

    async def get_tools(self) -> list[str]:
        return [f"tool:{name}" for name in self.servers]


def test_load_mcp_tools_builds_client_from_server_config(monkeypatch):
    FakeMCPClient.calls = []
    monkeypatch.setattr(tool_factory, "MultiServerMCPClient", FakeMCPClient)

    servers = {
        "k8s_read": {
            "transport": "streamable_http",
            "url": "http://example.test/mcp",
            "headers": {"Authorization": "Bearer read-token"},
        }
    }

    result = tool_factory.load_mcp_tools(servers)

    import asyncio

    assert asyncio.run(result) == ["tool:k8s_read"]
    assert FakeMCPClient.calls == [servers]


def test_tools_module_uses_factory_for_action_servers(monkeypatch):
    captured: list[dict[str, dict[str, Any]]] = []

    async def fake_load_mcp_tools(servers: dict[str, dict[str, Any]]) -> list[str]:
        captured.append(servers)
        return ["action-tool"]

    monkeypatch.setattr(tools, "load_mcp_tools", fake_load_mcp_tools)
    monkeypatch.setattr(tools, "create_tool_auth_jwt", lambda **kwargs: "tool-jwt")

    import asyncio

    assert asyncio.run(tools.get_action_tools()) == ["action-tool"]
    assert captured == [
        {
            "k8s_action": {
                "transport": "streamable_http",
                "url": tools.MCP_K8S_ACTION_URL,
                "headers": {"Authorization": "Bearer tool-jwt"},
            },
            "k8s_admin": {
                "transport": "streamable_http",
                "url": tools.MCP_K8S_ADMIN_URL,
                "headers": {"Authorization": "Bearer tool-jwt"},
            },
        }
    ]


def test_get_tools_defaults_to_reasoning_and_routes_action(monkeypatch):
    calls: list[str] = []

    async def fake_reasoning_tools(user_context=None) -> list[str]:
        calls.append("reasoning")
        return ["reasoning-tool"]

    async def fake_action_tools(user_context=None) -> list[str]:
        calls.append("action")
        return ["action-tool"]

    monkeypatch.setattr(tools, "get_reasoning_tools", fake_reasoning_tools)
    monkeypatch.setattr(tools, "get_action_tools", fake_action_tools)

    import asyncio

    assert asyncio.run(tools.get_tools()) == ["reasoning-tool"]
    assert asyncio.run(tools.get_tools(tools.ACTION_AGENT_V1)) == ["action-tool"]
    assert calls == ["reasoning", "action"]


def test_mcp_headers_use_tool_jwt_when_signing_key_is_configured(monkeypatch):
    calls: list[tuple[str, dict[str, object] | None]] = []

    def fake_create_tool_auth_jwt(
        *,
        agent_id: str,
        user_context: dict[str, object] | None,
    ) -> str:
        calls.append((agent_id, user_context))
        return "tool-jwt"

    monkeypatch.setattr(tools, "create_tool_auth_jwt", fake_create_tool_auth_jwt)

    user_context = {"email": "user@example.test", "groups": ["platform"]}

    assert tools.get_mcp_headers(tools.REASONING_AGENT_V1, user_context) == {
        "Authorization": "Bearer tool-jwt",
    }
    assert calls == [(tools.REASONING_AGENT_V1, user_context)]
