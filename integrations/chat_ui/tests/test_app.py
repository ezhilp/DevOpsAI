from __future__ import annotations

import unittest

import app


class ChatAppTests(unittest.TestCase):
    def test_chat_endpoint_uses_open_webui_chat(self) -> None:
        self.assertEqual(app.CHAT_ENDPOINT, "/open-webui/chat")

    def test_build_chat_payload_uses_messages_and_preserves_thread(self) -> None:
        payload = app.build_chat_payload("get pods", "thread-1")

        self.assertEqual(
            payload,
            {
                "messages": [
                    {
                        "role": "user",
                        "content": "get pods",
                    }
                ],
                "thread_id": "thread-1",
                "conversation_id": "thread-1",
            },
        )

    def test_normalize_agent_api_url_removes_trailing_slash(self) -> None:
        normalized = app.normalize_agent_api_url("http://localhost:9000/")

        self.assertEqual(normalized, "http://localhost:9000")

    def test_normalize_agent_api_url_uses_default_when_empty(self) -> None:
        normalized = app.normalize_agent_api_url(None)

        self.assertEqual(normalized, app.AGENT_API_URL)

    def test_normalize_agent_api_url_rejects_invalid_url(self) -> None:
        with self.assertRaises(ValueError):
            app.normalize_agent_api_url("localhost:9000")


if __name__ == "__main__":
    unittest.main()
