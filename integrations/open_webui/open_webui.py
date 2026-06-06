"""
title: DevOpsAI JWT Pipe
version: 0.2
"""

import os
import time
import logging
from typing import Optional

import httpx
import jwt
from pydantic import BaseModel, Field

log = logging.getLogger("devopsai-pipe")


class Pipe:
    class Valves(BaseModel):
        OPENAI_API_BASE_URL: str = Field(
            default=os.getenv(
                "OPENAI_API_BASE_URL", "http://host.docker.internal:9000/v1"
            )
        )
        OPEN_WEBUI_API_KEY: str = Field(default=os.getenv("OPEN_WEBUI_API_KEY", ""))
        DEVOPSAI_JWT_SIGNING_KEY: str = Field(
            default=os.getenv("DEVOPSAI_JWT_SIGNING_KEY", "")
        )
        DEVOPSAI_MODEL_ID: str = Field(
            default=os.getenv("DEVOPSAI_MODEL_ID", "devopsai-supervisor")
        )

    def __init__(self):
        """Load pipe configuration from OpenWebUI valves or environment."""
        self.valves = self.Valves()
        log.info("DevOpsAI Pipe initialized")
        log.info("OPENAI_API_BASE_URL=%s", self.valves.OPENAI_API_BASE_URL)
        log.info(
            "OPEN_WEBUI_API_KEY exists=%s", bool(self.valves.OPEN_WEBUI_API_KEY)
        )
        log.info(
            "DEVOPSAI_JWT_SIGNING_KEY exists=%s",
            bool(self.valves.DEVOPSAI_JWT_SIGNING_KEY),
        )
        log.info("DEVOPSAI_MODEL_ID=%s", self.valves.DEVOPSAI_MODEL_ID)

    def pipes(self):
        """Return the model entries OpenWebUI should expose for this pipe."""
        return [
            {
                "id": "devopsai-supervisor",
                "name": "DevOpsAI",
            }
        ]

    async def pipe(
        self,
        body: dict,
        __user__: Optional[dict] = None,
        __request__=None,
    ):
        """Forward an OpenWebUI chat request to DevOpsAI with a signed user JWT."""
        log.warning("========== DEVOPSAI PIPE EXECUTED ==========")

        user = __user__ or {}

        log.warning("Incoming body model=%s", body.get("model"))
        log.warning("Incoming messages count=%s", len(body.get("messages", [])))
        log.warning("OpenWebUI user keys=%s", list(user.keys()))

        self._require_valves()
        claims = self._build_user_claims(user)
        user_jwt = self._create_user_jwt(claims)

        log.warning("Generated JWT for email=%s", claims["email"])
        log.warning("JWT prefix=%s...", user_jwt[:20])
        log.warning("Groups=%s", claims["groups"])

        url = self._chat_completions_url()
        payload = self._build_payload(body)
        headers = self._build_headers(user_jwt)

        log.warning("Calling DevOpsAI URL=%s", url)
        log.warning("Forwarding model=%s", payload["model"])
        log.warning(
            "Forwarding headers: Authorization exists=%s, JWT exists=%s, Pipe=true",
            bool(headers["Authorization"]),
            bool(headers["X-DevOpsAI-User-JWT"]),
        )

        async with httpx.AsyncClient(timeout=300) as client:
            response = await client.post(
                url,
                json=payload,
                headers=headers,
            )

        log.warning("DevOpsAI response status=%s", response.status_code)

        if response.status_code >= 400:
            log.error("DevOpsAI error response=%s", response.text)
            response.raise_for_status()

        result = response.json()
        log.warning("DevOpsAI response keys=%s", list(result.keys()))
        return self._extract_content(result)

    def _require_valves(self) -> None:
        """Validate required pipe configuration before forwarding a request."""
        if not self.valves.OPEN_WEBUI_API_KEY:
            raise ValueError("OPEN_WEBUI_API_KEY is missing in pipe environment")

        if not self.valves.DEVOPSAI_JWT_SIGNING_KEY:
            raise ValueError("DEVOPSAI_JWT_SIGNING_KEY is missing in pipe environment")

    def _build_user_claims(self, user: dict) -> dict:
        """Create DevOpsAI user claims from OpenWebUI user metadata."""
        email = (
            user.get("email")
            or user.get("id")
            or user.get("name")
            or "openwebui-user@local"
        )
        groups = user.get("groups") or user.get("group_ids") or []
        now = int(time.time())
        return {
            "sub": email,
            "email": email,
            "name": user.get("name"),
            "role": user.get("role"),
            "groups": groups,
            "iss": "openwebui",
            "aud": "devopsai",
            "iat": now,
            "exp": now + 300,
        }

    def _create_user_jwt(self, claims: dict) -> str:
        """Sign OpenWebUI user claims for DevOpsAI chat authorization."""
        return jwt.encode(
            claims,
            self.valves.DEVOPSAI_JWT_SIGNING_KEY,
            algorithm="HS256",
        )

    def _chat_completions_url(self) -> str:
        """Build the DevOpsAI OpenAI-compatible chat completions URL."""
        return f"{self.valves.OPENAI_API_BASE_URL.rstrip('/')}/chat/completions"

    def _build_payload(self, body: dict) -> dict:
        """Build the OpenAI-compatible request body sent to DevOpsAI."""
        return {
            "model": self.valves.DEVOPSAI_MODEL_ID,
            "messages": body.get("messages", []),
            "stream": False,
        }

    def _build_headers(self, user_jwt: str) -> dict:
        """Build headers required by DevOpsAI chat endpoints."""
        return {
            "Authorization": f"Bearer {self.valves.OPEN_WEBUI_API_KEY}",
            "X-DevOpsAI-User-JWT": user_jwt,
            "X-DevOpsAI-Pipe": "true",
            "Content-Type": "application/json",
        }

    def _extract_content(self, result: dict) -> str:
        """Extract assistant content from an OpenAI-compatible response."""
        return result["choices"][0]["message"]["content"]
