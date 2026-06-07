from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error, probe_summary, resource_requirements
from app.connections import APPS_API, get_k8s_client


def read_statefulset(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one StatefulSet with replica, serviceName, container, and readiness diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'statefulset'")
    try:
        apps = get_k8s_client(api_type=APPS_API, cluster_id=cluster_id)
        statefulset = apps.read_namespaced_stateful_set(name=name, namespace=namespace)
        spec = getattr(statefulset, "spec", None)
        status = getattr(statefulset, "status", None)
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
        diagnostics = []
        desired = getattr(spec, "replicas", None) or 0
        ready = getattr(status, "ready_replicas", None) or 0
        if desired and ready < desired:
            diagnostics.append(f"Ready replicas {ready} are below desired replicas {desired}.")
        if not getattr(spec, "service_name", None):
            diagnostics.append("StatefulSet has no serviceName; stable network identity may not work as expected.")
        return {
            "success": True,
            "resource_type": "statefulset",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(statefulset),
                "service_name": getattr(spec, "service_name", None),
                "replicas": getattr(spec, "replicas", None),
                "ready_replicas": getattr(status, "ready_replicas", None),
                "current_replicas": getattr(status, "current_replicas", None),
                "updated_replicas": getattr(status, "updated_replicas", None),
            },
            "containers": containers,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="statefulset", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)
