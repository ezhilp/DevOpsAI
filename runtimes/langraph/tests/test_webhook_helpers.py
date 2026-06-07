from __future__ import annotations

from app.webhook.webhook import build_webhook_prompt, validate_webhook_request


def test_validate_webhook_request_approves_expected_shape():
    approved, reason = validate_webhook_request(
        {
            "source": "alerting",
            "message": "restart deployment demo in namespace default",
            "thread_id": "incident-123",
        }
    )

    assert approved is True
    assert reason == "approved"


def test_validate_webhook_request_rejects_missing_action_text():
    approved, reason = validate_webhook_request({"source": "alerting"})

    assert approved is False
    assert reason == "message or prompt must be a non-empty string"


def test_build_webhook_prompt_includes_details_context():
    prompt = build_webhook_prompt(
        {
            "system_type": "alerting",
            "message": "restart deployment demo",
            "details": {"namespace": "default"},
        }
    )

    assert prompt == (
        "Source system: alerting\n"
        "Message: restart deployment demo\n"
        "Details: {'namespace': 'default'}"
    )
