from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from functools import lru_cache
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

from runtimes.aws.agents.supervisor.app.config import AGENT_REGISTRY_IDS, AWS_REGION


@dataclass(frozen=True)
class AgentTarget:
    agent_url: str = ""
    agent_card_url: str = ""


async def invoke_discovered_agent(
    *,
    agent_name: str,
    prompt: str,
    namespace: str | None = None,
    registry_query: str = "",
) -> dict[str, Any]:
    target = await asyncio.to_thread(
        resolve_agent_target,
        registry_query=registry_query,
    )
    body = await asyncio.to_thread(
        invoke_runtime_url,
        agent_url=target.agent_url,
        prompt=prompt,
        namespace=namespace,
    )
    return {
        "agent": agent_name,
        "agent_url": target.agent_url,
        "agent_card_url": target.agent_card_url,
        "raw": body,
        "text": extract_text(body),
    }


def resolve_agent_target(*, registry_query: str = "") -> AgentTarget:
    if AGENT_REGISTRY_IDS and registry_query:
        discovered_target = search_registry_for_agent_target(registry_query)
        if discovered_target.agent_url:
            return discovered_target

    raise ValueError(
        "Unable to resolve AgentCore child agent. Configure AGENT_REGISTRY_IDS "
        "with registry records that expose an inline agent card or agent card URL."
    )


def search_registry_for_agent_target(search_query: str) -> AgentTarget:
    client = agentcore_client()
    next_token = None
    while True:
        request: dict[str, Any] = {
            "registryIds": AGENT_REGISTRY_IDS,
            "searchQuery": search_query,
            "maxResults": 10,
        }
        if next_token:
            request["nextToken"] = next_token
        response = client.search_registry_records(**request)
        for record in response.get("registryRecords", []):
            target = extract_agent_target(record)
            if target.agent_url:
                return target
        next_token = response.get("nextToken")
        if not next_token:
            return AgentTarget()


def extract_agent_target(record: dict[str, Any]) -> AgentTarget:
    inline_card = extract_inline_agent_card(record)
    if inline_card:
        agent_url = canonical_invocation_url(str(inline_card.get("url", "")).strip())
        return AgentTarget(agent_url=agent_url)

    agent_card_url = extract_agent_card_url(record)
    if not agent_card_url:
        return AgentTarget()

    card = fetch_agent_card(agent_card_url)
    agent_url = canonical_invocation_url(str(card.get("url", "")).strip())
    return AgentTarget(agent_url=agent_url, agent_card_url=agent_card_url)


def invoke_runtime_url(*, agent_url: str, prompt: str, namespace: str | None = None) -> dict[str, Any]:
    payload_body: dict[str, Any] = {"prompt": prompt}
    if namespace:
        payload_body["namespace"] = namespace

    body = json.dumps(payload_body).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id": new_runtime_session_id(),
    }
    response = signed_http_request("POST", canonical_invocation_url(agent_url), body=body, headers=headers)
    return {
        "status_code": response["status_code"],
        "content_type": response["headers"].get("Content-Type"),
        "body": parse_json_or_text(response["body"]),
    }


def canonical_invocation_url(agent_url: str) -> str:
    if not agent_url:
        raise ValueError("Agent card is missing required 'url'")

    parsed = urlparse(agent_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Agent card URL must be an absolute HTTP URL: {agent_url}")

    path = parsed.path.rstrip("/")
    if not path.endswith("/invocations"):
        raise ValueError(f"Agent card URL must point to an /invocations endpoint: {agent_url}")
    return parsed._replace(path=path).geturl()


def new_runtime_session_id() -> str:
    return f"supervisor-{uuid4().hex}"


def extract_agent_card_url(record: dict[str, Any]) -> str:
    urls = extract_urls(record)
    card_urls = [
        url for url in urls
        if "agent-card.json" in url or "/.well-known/" in url
    ]
    if card_urls:
        return card_urls[0]
    return urls[0] if urls else ""


def extract_inline_agent_card(value: Any) -> dict[str, Any]:
    cards: list[dict[str, Any]] = []

    def maybe_add_card(node: Any) -> None:
        if isinstance(node, dict) and isinstance(node.get("url"), str):
            cards.append(node)

    def walk(node: Any) -> None:
        maybe_add_card(node)
        if isinstance(node, dict):
            for key, child in node.items():
                if key == "inlineContent" and isinstance(child, str):
                    parsed = parse_json_or_text(child)
                    maybe_add_card(parsed)
                    walk(parsed)
                else:
                    walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)
        elif isinstance(node, str) and node.lstrip().startswith("{"):
            parsed = parse_json_or_text(node)
            maybe_add_card(parsed)
            walk(parsed)

    walk(value)
    return cards[0] if cards else {}


def extract_urls(value: Any) -> list[str]:
    urls: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)
        elif isinstance(node, str):
            parsed = urlparse(node)
            if parsed.scheme in {"http", "https"} and parsed.netloc:
                urls.append(node)

    walk(value)
    return urls


def fetch_agent_card(agent_card_url: str) -> dict[str, Any]:
    headers = {"Accept": "application/json"}
    try:
        response = unsigned_http_request("GET", agent_card_url, headers=headers)
    except urllib.error.HTTPError as exc:
        if exc.code not in {401, 403}:
            raise
        response = signed_http_request("GET", agent_card_url, headers=headers)

    body = parse_json_or_text(response["body"])
    if not isinstance(body, dict):
        raise ValueError(f"Agent card URL did not return a JSON object: {agent_card_url}")
    return body


def unsigned_http_request(
    method: str,
    url: str,
    *,
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    request = urllib.request.Request(url=url, data=body, headers=headers or {}, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        return {
            "status_code": response.status,
            "headers": dict(response.headers.items()),
            "body": response.read(),
        }


def signed_http_request(
    method: str,
    url: str,
    *,
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    from botocore.auth import SigV4Auth
    from botocore.awsrequest import AWSRequest

    credentials = boto3_session().get_credentials()
    if credentials is None:
        raise RuntimeError("AWS credentials are required to sign AgentCore runtime URL requests")

    aws_request = AWSRequest(method=method, url=url, data=body, headers=headers or {})
    SigV4Auth(credentials.get_frozen_credentials(), "bedrock-agentcore", AWS_REGION).add_auth(aws_request)
    prepared = aws_request.prepare()
    request = urllib.request.Request(
        url=prepared.url,
        data=prepared.body,
        headers=dict(prepared.headers.items()),
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return {
                "status_code": response.status,
                "headers": dict(response.headers.items()),
                "body": response.read(),
            }
    except urllib.error.HTTPError as exc:
        error_body = exc.read()
        raise RuntimeError(
            f"AgentCore runtime URL request failed with HTTP {exc.code}: "
            f"{error_body.decode('utf-8', errors='replace')}"
        ) from exc


def parse_json_or_text(body: bytes | str) -> Any:
    text = body.decode("utf-8") if isinstance(body, bytes) else body
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"text": text}


def extract_text(value: Any) -> str:
    texts: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("kind") == "text" and isinstance(node.get("text"), str):
                texts.append(node["text"])
            elif node.get("type") == "text" and isinstance(node.get("text"), str):
                texts.append(node["text"])
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(value.get("body", value) if isinstance(value, dict) else value)
    if texts:
        return "\n".join(texts)
    return json.dumps(value, default=str)


@lru_cache(maxsize=1)
def agentcore_client() -> Any:
    return boto3_session().client("bedrock-agentcore", region_name=AWS_REGION)


@lru_cache(maxsize=1)
def boto3_session() -> Any:
    import boto3

    return boto3.Session(region_name=AWS_REGION)
