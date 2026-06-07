from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error, probe_summary, resource_requirements
from app.connections import APPS_API, get_k8s_client


def read_daemonset(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one DaemonSet with rollout, scheduling, container, and probe diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'daemonset'")
    try:
        apps = get_k8s_client(api_type=APPS_API, cluster_id=cluster_id)
        daemonset = apps.read_namespaced_daemon_set(name=name, namespace=namespace)
        spec = getattr(daemonset, "spec", None)
        status = getattr(daemonset, "status", None)
        pod_spec = getattr(getattr(spec, "template", None), "spec", None)
        containers = [
            {
                "name": getattr(container, "name", None),
                "image": getattr(container, "image", None),
                "resources": resource_requirements(container),
                "readiness_probe": probe_summary(getattr(container, "readiness_probe", None)),
            }
            for container in getattr(pod_spec, "containers", None) or []
        ]
        diagnostics = _daemonset_diagnostics(status, containers)
        return {
            "success": True,
            "resource_type": "daemonset",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(daemonset),
                "selector": dict(getattr(getattr(spec, "selector", None), "match_labels", None) or {}),
                "desired_number_scheduled": getattr(status, "desired_number_scheduled", None),
                "current_number_scheduled": getattr(status, "current_number_scheduled", None),
                "number_ready": getattr(status, "number_ready", None),
                "updated_number_scheduled": getattr(status, "updated_number_scheduled", None),
                "number_unavailable": getattr(status, "number_unavailable", None),
            },
            "containers": containers,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="daemonset", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)


def _daemonset_diagnostics(status: Any, containers: list[dict[str, Any]]) -> list[str]:
    diagnostics = []
    desired = getattr(status, "desired_number_scheduled", None) or 0
    ready = getattr(status, "number_ready", None) or 0
    unavailable = getattr(status, "number_unavailable", None) or 0
    if desired and ready < desired:
        diagnostics.append(f"DaemonSet ready pods {ready} are below desired scheduled pods {desired}.")
    if unavailable:
        diagnostics.append(f"DaemonSet has {unavailable} unavailable pod(s).")
    for container in containers:
        requests = container["resources"]["requests"]
        if not requests.get("cpu") or not requests.get("memory"):
            diagnostics.append(f"Container {container['name']} is missing CPU or memory requests.")
        if not container["readiness_probe"]:
            diagnostics.append(f"Container {container['name']} has no readiness probe.")
    return diagnostics
