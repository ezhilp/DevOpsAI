from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error, probe_summary, resource_requirements
from app.connections import APPS_API, get_k8s_client


def read_deployment(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one Deployment with compact rollout, selector, container, and probe diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'deployment'")
    try:
        apps = get_k8s_client(api_type=APPS_API, cluster_id=cluster_id)
        deployment = apps.read_namespaced_deployment(name=name, namespace=namespace)
        spec = getattr(deployment, "spec", None)
        status = getattr(deployment, "status", None)
        template = getattr(spec, "template", None)
        pod_spec = getattr(template, "spec", None)
        containers = [_container_summary(container) for container in getattr(pod_spec, "containers", None) or []]
        diagnostics = _deployment_diagnostics(spec, status, containers)
        return {
            "success": True,
            "resource_type": "deployment",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(deployment),
                "replicas": getattr(spec, "replicas", None),
                "ready_replicas": getattr(status, "ready_replicas", None),
                "available_replicas": getattr(status, "available_replicas", None),
                "updated_replicas": getattr(status, "updated_replicas", None),
                "selector": dict(getattr(getattr(spec, "selector", None), "match_labels", None) or {}),
                "template_labels": dict(getattr(getattr(template, "metadata", None), "labels", None) or {}),
                "conditions": [
                    {
                        "type": getattr(condition, "type", None),
                        "status": getattr(condition, "status", None),
                        "reason": getattr(condition, "reason", None),
                        "message": getattr(condition, "message", None),
                    }
                    for condition in getattr(status, "conditions", None) or []
                ],
            },
            "containers": containers,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="deployment", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)


def _container_summary(container: Any) -> dict[str, Any]:
    return {
        "name": getattr(container, "name", None),
        "image": getattr(container, "image", None),
        "ports": [
            {
                "name": getattr(port, "name", None),
                "container_port": getattr(port, "container_port", None),
            }
            for port in getattr(container, "ports", None) or []
        ],
        "resources": resource_requirements(container),
        "probes": {
            "liveness": probe_summary(getattr(container, "liveness_probe", None)),
            "readiness": probe_summary(getattr(container, "readiness_probe", None)),
            "startup": probe_summary(getattr(container, "startup_probe", None)),
        },
    }


def _deployment_diagnostics(spec: Any, status: Any, containers: list[dict[str, Any]]) -> list[str]:
    diagnostics = []
    desired = getattr(spec, "replicas", None) or 0
    ready = getattr(status, "ready_replicas", None) or 0
    available = getattr(status, "available_replicas", None) or 0
    if desired and ready < desired:
        diagnostics.append(f"Ready replicas {ready} are below desired replicas {desired}.")
    if desired and available < desired:
        diagnostics.append(f"Available replicas {available} are below desired replicas {desired}.")
    selector = dict(getattr(getattr(spec, "selector", None), "match_labels", None) or {})
    template_labels = dict(getattr(getattr(getattr(spec, "template", None), "metadata", None), "labels", None) or {})
    if selector and not all(template_labels.get(key) == value for key, value in selector.items()):
        diagnostics.append("Deployment selector does not fully match pod template labels.")
    for container in containers:
        requests = container["resources"]["requests"]
        if not requests.get("cpu") or not requests.get("memory"):
            diagnostics.append(f"Container {container['name']} is missing CPU or memory requests.")
        if not container["probes"]["readiness"]:
            diagnostics.append(f"Container {container['name']} has no readiness probe.")
        for probe_name, probe in container["probes"].items():
            if probe and probe["http_path"] in {None, "", "/"}:
                diagnostics.append(f"{probe_name} probe for container {container['name']} may not target a real health path.")
    return diagnostics
