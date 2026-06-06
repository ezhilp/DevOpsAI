from __future__ import annotations

from fastapi.testclient import TestClient

from app import server


def test_openai_models_requires_service_bearer_token(monkeypatch):
    monkeypatch.setattr(server, "OPEN_WEBUI_API_KEY", "test-token")

    client = TestClient(server.app)
    response = client.get(
        "/v1/models",
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "invalid bearer token"


def test_openai_models_does_not_require_user_jwt(monkeypatch):
    monkeypatch.setattr(server, "OPEN_WEBUI_API_KEY", "test-token")

    client = TestClient(server.app)
    response = client.get(
        "/v1/models",
        headers={
            "Authorization": "Bearer test-token",
        },
    )

    assert response.status_code == 200
    assert response.json()["data"][0]["id"] == "devopsai-supervisor"


def test_open_webui_chat_validates_user_jwt_and_calls_agent(monkeypatch):
    calls: list[tuple[str, str, dict[str, object] | None]] = []

    def fake_require_openwebui_request(
        *,
        authorization: str | None,
        x_devopsai_user_jwt: str | None,
    ) -> dict[str, object]:
        assert authorization == "Bearer test-token"
        assert x_devopsai_user_jwt == "user-jwt"
        return {"sub": "user@example.test", "email": "user@example.test", "groups": ["platform"]}

    async def fake_call_agent(
        prompt: str,
        *,
        thread_id: str,
        user_context: dict[str, object] | None = None,
    ):
        calls.append((prompt, thread_id, user_context))
        return {
            "answer": "ok",
            "route": "reasoning",
            "thread_id": thread_id,
            "elapsed_seconds": 0.01,
        }

    monkeypatch.setattr(server, "OPEN_WEBUI_API_KEY", "test-token")
    monkeypatch.setattr(server, "require_openwebui_request", fake_require_openwebui_request)
    monkeypatch.setattr(server, "call_agent", fake_call_agent)

    client = TestClient(server.app)
    response = client.post(
        "/open-webui/chat",
        headers={
            "Authorization": "Bearer test-token",
            "X-DevOpsAI-User-JWT": "user-jwt",
        },
        json={
            "messages": [{"role": "user", "content": "get pods"}],
            "conversation_id": "conversation-1",
        },
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "ok"
    assert calls == [
        (
            "get pods",
            "conversation-1",
            {"sub": "user@example.test", "email": "user@example.test", "groups": ["platform"]},
        )
    ]


def test_open_webui_chat_allows_local_test_tool_without_auth(monkeypatch):
    calls: list[tuple[str, str, dict[str, object] | None]] = []

    async def fake_call_agent(
        prompt: str,
        *,
        thread_id: str,
        user_context: dict[str, object] | None = None,
    ):
        calls.append((prompt, thread_id, user_context))
        return {
            "answer": "ok",
            "route": "reasoning",
            "thread_id": thread_id,
            "elapsed_seconds": 0.01,
        }

    monkeypatch.setattr(server, "call_agent", fake_call_agent)

    client = TestClient(server.app)
    response = client.post(
        "/open-webui/chat",
        json={
            "messages": [{"role": "user", "content": "get pods"}],
            "conversation_id": "conversation-1",
        },
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "ok"
    assert calls == [
        (
            "get pods",
            "conversation-1",
            {
                "sub": "local-test-ui",
                "email": "",
                "groups": [],
                "name": "Local Test UI",
                "role": "test-tool",
            },
        )
    ]


def test_openai_chat_completions_validates_user_jwt_and_calls_agent(monkeypatch):
    calls: list[tuple[str, str, dict[str, object] | None]] = []

    def fake_require_openwebui_request(
        *,
        authorization: str | None,
        x_devopsai_user_jwt: str | None,
    ) -> dict[str, object]:
        assert authorization == "Bearer test-token"
        assert x_devopsai_user_jwt == "user-jwt"
        return {"sub": "user@example.test", "email": "user@example.test", "groups": ["platform"]}

    async def fake_call_agent(
        prompt: str,
        *,
        thread_id: str,
        user_context: dict[str, object] | None = None,
    ):
        calls.append((prompt, thread_id, user_context))
        return {
            "answer": "pod details",
            "route": "reasoning",
            "thread_id": thread_id,
            "elapsed_seconds": 0.01,
        }

    monkeypatch.setattr(server, "OPEN_WEBUI_API_KEY", "test-token")
    monkeypatch.setattr(server, "require_openwebui_request", fake_require_openwebui_request)
    monkeypatch.setattr(server, "call_agent", fake_call_agent)

    client = TestClient(server.app)
    response = client.post(
        "/v1/chat/completions",
        headers={
            "Authorization": "Bearer test-token",
            "X-DevOpsAI-User-JWT": "user-jwt",
        },
        json={
            "model": "devopsai",
            "messages": [{"role": "user", "content": "get pod details"}],
            "conversation_id": "conversation-1",
        },
    )

    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == "pod details"
    assert calls == [
        (
            "get pod details",
            "conversation-1",
            {"sub": "user@example.test", "email": "user@example.test", "groups": ["platform"]},
        )
    ]
