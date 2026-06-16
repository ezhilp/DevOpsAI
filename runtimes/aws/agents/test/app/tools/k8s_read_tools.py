from __future__ import annotations

from typing import Any

from app.config import DEFAULT_NAMESPACE


def _scope(namespace: str | None) -> dict[str, str]:
    return {
        "namespace": namespace or DEFAULT_NAMESPACE,
    }


def list_pods(namespace: str | None = None) -> dict[str, Any]:
    # TODO: Replace this dummy implementation with a read-only MCP Gateway tool call.
    scope = _scope(namespace)
    return {
        **scope,
        "items": [
            {"name": "api-7d8f9b6c4f-k2l9m", "phase": "Running", "ready": "1/1"},
            {"name": "worker-6f79b8b9dd-v4n2x", "phase": "Running", "ready": "1/1"},
        ],
    }


def get_pod_details(name: str, namespace: str | None = None) -> dict[str, Any]:
    # TODO: Replace this dummy implementation with a read-only MCP Gateway tool call.
    return {
        **_scope(namespace),
        "name": name,
        "kind": "Pod",
        "phase": "Running",
        "ready": "1/1",
        "restart_count": 0,
        "diagnostics": ["Dummy pod is healthy."],
    }


def list_deployments(namespace: str | None = None) -> dict[str, Any]:
    # TODO: Replace this dummy implementation with a read-only MCP Gateway tool call.
    scope = _scope(namespace)
    return {
        **scope,
        "items": [
            {"name": "api", "ready": "3/3", "available": 3},
            {"name": "worker", "ready": "2/2", "available": 2},
        ],
    }


def get_deployment_details(name: str, namespace: str | None = None) -> dict[str, Any]:
    # TODO: Replace this dummy implementation with a read-only MCP Gateway tool call.
    return {
        **_scope(namespace),
        "name": name,
        "kind": "Deployment",
        "ready": "3/3",
        "available_replicas": 3,
        "desired_replicas": 3,
        "diagnostics": ["Dummy deployment is fully available."],
    }
