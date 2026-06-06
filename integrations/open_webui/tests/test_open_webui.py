from __future__ import annotations

import unittest

import jwt

import open_webui


class OpenWebUIPipeTests(unittest.TestCase):
    def make_pipe(self) -> open_webui.Pipe:
        pipe = open_webui.Pipe()
        pipe.valves.OPENAI_API_BASE_URL = "http://agent.example/v1/"
        pipe.valves.OPEN_WEBUI_API_KEY = "service-token"
        pipe.valves.DEVOPSAI_JWT_SIGNING_KEY = "signing-key-with-at-least-32-bytes"
        pipe.valves.DEVOPSAI_MODEL_ID = "devopsai-supervisor"
        return pipe

    def test_pipes_exposes_devopsai_model(self) -> None:
        pipe = self.make_pipe()

        self.assertEqual(
            pipe.pipes(),
            [{"id": "devopsai-supervisor", "name": "DevOpsAI"}],
        )

    def test_build_user_claims_prefers_email_and_groups(self) -> None:
        pipe = self.make_pipe()

        claims = pipe._build_user_claims(
            {
                "email": "user@example.test",
                "name": "User",
                "role": "admin",
                "groups": ["platform"],
            }
        )

        self.assertEqual(claims["sub"], "user@example.test")
        self.assertEqual(claims["email"], "user@example.test")
        self.assertEqual(claims["groups"], ["platform"])
        self.assertEqual(claims["iss"], "openwebui")
        self.assertEqual(claims["aud"], "devopsai")

    def test_create_user_jwt_signs_claims_for_devopsai(self) -> None:
        pipe = self.make_pipe()
        claims = pipe._build_user_claims({"email": "user@example.test"})

        token = pipe._create_user_jwt(claims)
        decoded = jwt.decode(
            token,
            pipe.valves.DEVOPSAI_JWT_SIGNING_KEY,
            algorithms=["HS256"],
            audience="devopsai",
            issuer="openwebui",
        )

        self.assertEqual(decoded["sub"], "user@example.test")

    def test_build_payload_uses_configured_model_and_messages(self) -> None:
        pipe = self.make_pipe()

        payload = pipe._build_payload(
            {"messages": [{"role": "user", "content": "hello"}]}
        )

        self.assertEqual(
            payload,
            {
                "model": "devopsai-supervisor",
                "messages": [{"role": "user", "content": "hello"}],
                "stream": False,
            },
        )

    def test_build_headers_forwards_service_token_and_user_jwt(self) -> None:
        pipe = self.make_pipe()

        headers = pipe._build_headers("user-jwt")

        self.assertEqual(headers["Authorization"], "Bearer service-token")
        self.assertEqual(headers["X-DevOpsAI-User-JWT"], "user-jwt")
        self.assertEqual(headers["X-DevOpsAI-Pipe"], "true")

    def test_require_valves_rejects_missing_required_values(self) -> None:
        pipe = self.make_pipe()
        pipe.valves.OPEN_WEBUI_API_KEY = ""

        with self.assertRaises(ValueError):
            pipe._require_valves()

    def test_extract_content_reads_openai_compatible_response(self) -> None:
        pipe = self.make_pipe()

        self.assertEqual(
            pipe._extract_content(
                {"choices": [{"message": {"content": "answer"}}]}
            ),
            "answer",
        )


if __name__ == "__main__":
    unittest.main()
