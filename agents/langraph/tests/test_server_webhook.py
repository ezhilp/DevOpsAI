from __future__ import annotations

from fastapi.testclient import TestClient

from app import server


def test_webhook_schedules_action_and_returns_empty_accepted(monkeypatch):
    calls: list[tuple[str, str]] = []

    async def fake_run_webhook_action(prompt: str, thread_id: str) -> None:
        calls.append((prompt, thread_id))

    monkeypatch.setattr(server, "WEBHOOK_TOKEN", "test-token")
    monkeypatch.setattr(server, "run_webhook_action", fake_run_webhook_action)

    client = TestClient(server.app)
    response = client.post(
        "/webhook",
        headers={"Authorization": "Bearer test-token"},
        json={
            "source": "alerting",
            "message": "restart deployment demo in namespace default",
            "thread_id": "incident-123",
        },
    )

    assert response.status_code == 202
    assert response.content == b""
    assert calls == [
        (
            "Source system: alerting\nMessage: restart deployment demo in namespace default",
            "incident-123",
        )
    ]


def test_webhook_logs_and_skips_agent_for_invalid_payload(monkeypatch, caplog):
    calls: list[tuple[str, str]] = []

    async def fake_run_webhook_action(prompt: str, thread_id: str) -> None:
        calls.append((prompt, thread_id))

    monkeypatch.setattr(server, "WEBHOOK_TOKEN", "test-token")
    monkeypatch.setattr(server, "run_webhook_action", fake_run_webhook_action)

    client = TestClient(server.app)
    response = client.post(
        "/webhook",
        headers={"Authorization": "Bearer test-token"},
        json={"source": "alerting"},
    )

    assert response.status_code == 202
    assert response.content == b""
    assert calls == []
    assert "Rejected webhook payload before agent call" in caplog.text


def test_webhook_skips_agent_when_thread_id_is_not_string(monkeypatch):
    calls: list[tuple[str, str]] = []

    async def fake_run_webhook_action(prompt: str, thread_id: str) -> None:
        calls.append((prompt, thread_id))

    monkeypatch.setattr(server, "WEBHOOK_TOKEN", "test-token")
    monkeypatch.setattr(server, "run_webhook_action", fake_run_webhook_action)

    client = TestClient(server.app)
    response = client.post(
        "/webhook",
        headers={"Authorization": "Bearer test-token"},
        json={
            "source": "alerting",
            "message": "restart deployment demo in namespace default",
            "thread_id": 123,
        },
    )

    assert response.status_code == 202
    assert response.content == b""
    assert calls == []
