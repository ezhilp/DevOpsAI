from __future__ import annotations

from typing import Any

from kubernetes.client.exceptions import ApiException


def metadata_summary(resource: Any) -> dict[str, Any]:
    metadata = getattr(resource, "metadata", None)
    return {
        "name": getattr(metadata, "name", None),
        "namespace": getattr(metadata, "namespace", None),
        "labels": dict(getattr(metadata, "labels", None) or {}),
        "annotations": dict(getattr(metadata, "annotations", None) or {}),
        "owner_references": [
            {
                "kind": getattr(owner, "kind", None),
                "name": getattr(owner, "name", None),
            }
            for owner in getattr(metadata, "owner_references", None) or []
        ],
    }


def safe_items(resource_list: Any) -> list[Any]:
    return list(getattr(resource_list, "items", None) or [])


def labels_match(labels: dict[str, str], selector: dict[str, str]) -> bool:
    return bool(selector) and all(labels.get(key) == value for key, value in selector.items())


def object_error(
    *,
    resource_type: str,
    name: str,
    namespace: str | None,
    cluster_id: str | None,
    exc: Exception,
) -> dict[str, Any]:
    error: dict[str, Any] = {
        "type": type(exc).__name__,
        "message": str(exc),
    }
    if isinstance(exc, ApiException):
        error["status"] = getattr(exc, "status", None)
        error["reason"] = getattr(exc, "reason", None)
        if getattr(exc, "body", None):
            error["message"] = exc.body

    return {
        "success": False,
        "resource_type": resource_type,
        "name": name,
        "namespace": namespace,
        "cluster_id": cluster_id,
        "error": error,
        "diagnostics": [
            "Unable to read the resource. Verify the name, namespace, cluster context, and RBAC permissions."
        ],
    }


def container_ports(containers: list[Any]) -> set[str]:
    ports = set()
    for container in containers:
        for port in getattr(container, "ports", None) or []:
            container_port = getattr(port, "container_port", None)
            name = getattr(port, "name", None)
            if container_port is not None:
                ports.add(str(container_port))
            if name:
                ports.add(str(name))
    return ports


def probe_summary(probe: Any) -> dict[str, Any] | None:
    if not probe:
        return None
    http_get = getattr(probe, "http_get", None)
    return {
        "http_path": getattr(http_get, "path", None) if http_get else None,
        "http_port": str(getattr(http_get, "port", None)) if http_get and getattr(http_get, "port", None) is not None else None,
        "initial_delay_seconds": getattr(probe, "initial_delay_seconds", None),
        "period_seconds": getattr(probe, "period_seconds", None),
        "timeout_seconds": getattr(probe, "timeout_seconds", None),
    }


def resource_requirements(container: Any) -> dict[str, Any]:
    resources = getattr(container, "resources", None)
    return {
        "requests": dict(getattr(resources, "requests", None) or {}),
        "limits": dict(getattr(resources, "limits", None) or {}),
    }
