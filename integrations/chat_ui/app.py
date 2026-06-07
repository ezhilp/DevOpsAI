from __future__ import annotations

import json
import mimetypes
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib import error, request


if sys.version_info < (3, 12):
    raise RuntimeError("Kubernetes Agent Chat UI requires Python 3.12 or newer.")

BASE_DIR = Path(__file__).resolve().parent
AGENT_API_URL = os.getenv("AGENT_API_URL", "http://localhost:8010").rstrip("/")
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8501"))
REQUEST_TIMEOUT_SECONDS = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "120"))
CHAT_ENDPOINT = "/open-webui/chat"


def build_chat_payload(prompt: str, thread_id: str) -> dict[str, Any]:
    """Build the OpenWebUI-compatible chat payload for the agent endpoint."""
    return {
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "thread_id": thread_id,
        "conversation_id": thread_id,
    }


def normalize_agent_api_url(agent_api_url: str | None) -> str:
    """Validate and normalize the agent base URL entered in the test UI."""
    value = (agent_api_url or AGENT_API_URL).strip().rstrip("/")
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("agent_api_url must be an http or https URL")
    return value


class ChatHandler(BaseHTTPRequestHandler):
    server_version = "K8sAgentChat/0.1"

    def do_GET(self) -> None:
        """Serve the chat page, health proxy, static assets, or a 404 response."""
        if self.path == "/":
            self._send_file(BASE_DIR / "templates" / "index.html", "text/html")
            return

        if self.path == "/api/health":
            self._proxy_json("GET", "/health")
            return

        if self.path.startswith("/static/"):
            relative = self.path.removeprefix("/static/").split("?", 1)[0]
            self._send_file(BASE_DIR / "static" / relative)
            return

        self._send_json({"detail": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        """Handle local API calls for health checks and chat proxying."""
        if self.path == "/api/health":
            payload = self._read_json()
            self._proxy_json(
                "GET",
                "/health",
                agent_api_url=payload.get("agent_api_url"),
            )
            return

        if self.path == "/api/chat":
            payload = self._read_json()
            if not payload.get("prompt") or not payload.get("thread_id"):
                self._send_json(
                    {"detail": "prompt and thread_id are required"},
                    HTTPStatus.BAD_REQUEST,
                )
                return

            self._proxy_json(
                "POST",
                CHAT_ENDPOINT,
                build_chat_payload(payload["prompt"], payload["thread_id"]),
                agent_api_url=payload.get("agent_api_url"),
            )
            return

        self._send_json({"detail": "Not found"}, HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args: Any) -> None:
        """Write HTTP access logs to stdout for local debugging."""
        print(f"{self.address_string()} - {format % args}")

    def _read_json(self) -> dict[str, Any]:
        """Read and parse a JSON request body, returning an empty dict on failure."""
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}

        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def _proxy_json(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        agent_api_url: str | None = None,
    ) -> None:
        """Proxy a JSON request to the configured agent API and relay the response."""
        try:
            api_url = self._normalize_agent_api_url(agent_api_url)
        except ValueError as exc:
            self._send_json({"detail": str(exc)}, HTTPStatus.BAD_REQUEST)
            return

        body = None if payload is None else json.dumps(payload).encode("utf-8")
        upstream = request.Request(
            f"{api_url}{path}",
            data=body,
            method=method,
            headers={"Content-Type": "application/json"},
        )

        try:
            with request.urlopen(upstream, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                data = json.loads(response.read().decode("utf-8"))
                if path == "/health":
                    data = {
                        "status": "ok",
                        "agent_api_url": api_url,
                        "agent": data,
                    }
                self._send_json(data, HTTPStatus(response.status))
        except error.HTTPError as exc:
            self._send_json(
                {"detail": exc.read().decode("utf-8") or str(exc)},
                HTTPStatus(exc.code),
            )
        except error.URLError as exc:
            self._send_json(
                {"detail": f"Agent is unavailable: {exc.reason}"},
                HTTPStatus.BAD_GATEWAY,
            )

    def _normalize_agent_api_url(self, agent_api_url: str | None) -> str:
        """Normalize the agent URL for this handler instance."""
        return normalize_agent_api_url(agent_api_url)

    def _send_file(self, path: Path, content_type: str | None = None) -> None:
        """Serve a static file only when it resolves inside the UI directory."""
        try:
            resolved = path.resolve()
            resolved.relative_to(BASE_DIR)
        except ValueError:
            self._send_json({"detail": "Not found"}, HTTPStatus.NOT_FOUND)
            return

        if not resolved.is_file():
            self._send_json({"detail": "Not found"}, HTTPStatus.NOT_FOUND)
            return

        body = resolved.read_bytes()
        content_type = content_type or mimetypes.guess_type(resolved.name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload: dict[str, Any], status: HTTPStatus) -> None:
        """Send a JSON response with a fixed content length."""
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    """Start the local chat UI HTTP server."""
    server = ThreadingHTTPServer((HOST, PORT), ChatHandler)
    print(f"Kubernetes Agent Chat UI listening on http://localhost:{PORT}")
    print(f"Agent API: {AGENT_API_URL}")
    server.serve_forever()


if __name__ == "__main__":
    main()
