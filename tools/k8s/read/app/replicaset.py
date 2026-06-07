from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error, probe_summary, resource_requirements
from app.connections import APPS_API, get_k8s_client


def read_replicaset(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one ReplicaSet with owner, selector, replica, and pod template diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'replicaset'")
    try:
        apps = get_k8s_client(api_type=APPS_API, cluster_id=cluster_id)
        replicaset = apps.read_namespaced_replica_set(name=name, namespace=namespace)
        spec = getattr(replicaset, "spec", None)
        status = getattr(replicaset, "status", None)
        template = getattr(spec, "template", None)
        pod_spec = getattr(template, "spec", None)
        containers = [
            {
                "name": getattr(container, "name", None),
                "image": getattr(container, "image", None),
                "resources": resource_requirements(container),
                "readiness_probe": probe_summary(getattr(container, "readiness_probe", None)),
            }
            for container in getattr(pod_spec, "containers", None) or []
        ]
        deployment = _owning_deployment(replicaset)
        diagnostics = _replicaset_diagnostics(spec, status, containers, deployment)
        return {
            "success": True,
            "resource_type": "replicaset",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(replicaset),
                "deployment": deployment,
                "replicas": getattr(spec, "replicas", None),
                "ready_replicas": getattr(status, "ready_replicas", None),
                "available_replicas": getattr(status, "available_replicas", None),
                "fully_labeled_replicas": getattr(status, "fully_labeled_replicas", None),
                "selector": dict(getattr(getattr(spec, "selector", None), "match_labels", None) or {}),
                "template_labels": dict(getattr(getattr(template, "metadata", None), "labels", None) or {}),
            },
            "containers": containers,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="replicaset", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)


def _owning_deployment(replicaset: Any) -> str | None:
    for owner in getattr(getattr(replicaset, "metadata", None), "owner_references", None) or []:
        if getattr(owner, "kind", None) == "Deployment":
            return getattr(owner, "name", None)
    return None


def _replicaset_diagnostics(
    spec: Any,
    status: Any,
    containers: list[dict[str, Any]],
    deployment: str | None,
) -> list[str]:
    diagnostics = []
    desired = getattr(spec, "replicas", None) or 0
    ready = getattr(status, "ready_replicas", None) or 0
    available = getattr(status, "available_replicas", None) or 0
    if not deployment:
        diagnostics.append("ReplicaSet is not owned by a Deployment; pod-to-deployment ownership chain stops here.")
    if desired and ready < desired:
        diagnostics.append(f"Ready replicas {ready} are below desired replicas {desired}.")
    if desired and available < desired:
        diagnostics.append(f"Available replicas {available} are below desired replicas {desired}.")
    selector = dict(getattr(getattr(spec, "selector", None), "match_labels", None) or {})
    template_labels = dict(getattr(getattr(getattr(spec, "template", None), "metadata", None), "labels", None) or {})
    if selector and not all(template_labels.get(key) == value for key, value in selector.items()):
        diagnostics.append("ReplicaSet selector does not fully match pod template labels.")
    for container in containers:
        requests = container["resources"]["requests"]
        if not requests.get("cpu") or not requests.get("memory"):
            diagnostics.append(f"Container {container['name']} is missing CPU or memory requests.")
        if not container["readiness_probe"]:
            diagnostics.append(f"Container {container['name']} has no readiness probe.")
    return diagnostics
