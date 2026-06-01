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


class ChatHandler(BaseHTTPRequestHandler):
    server_version = "K8sAgentChat/0.1"

    def do_GET(self) -> None:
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
                "/reason",
                {
                    "prompt": payload["prompt"],
                    "thread_id": payload["thread_id"],
                },
                agent_api_url=payload.get("agent_api_url"),
            )
            return

        self._send_json({"detail": "Not found"}, HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")

    def _read_json(self) -> dict[str, Any]:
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
                {"detail": f"Reasoning agent is unavailable: {exc.reason}"},
                HTTPStatus.BAD_GATEWAY,
            )

    def _normalize_agent_api_url(self, agent_api_url: str | None) -> str:
        value = (agent_api_url or AGENT_API_URL).strip().rstrip("/")
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("agent_api_url must be an http or https URL")
        return value

    def _send_file(self, path: Path, content_type: str | None = None) -> None:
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
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), ChatHandler)
    print(f"Kubernetes Agent Chat UI listening on http://localhost:{PORT}")
    print(f"Reasoning agent API: {AGENT_API_URL}")
    server.serve_forever()


if __name__ == "__main__":
    main()
