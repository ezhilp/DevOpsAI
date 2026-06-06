from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import AUTOSCALING_V2_API, get_k8s_client


def read_hpa(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one HorizontalPodAutoscaler with scale target, replica, and metrics diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'horizontalpodautoscaler'")
    try:
        autoscaling = get_k8s_client(api_type=AUTOSCALING_V2_API, cluster_id=cluster_id)
        hpa = autoscaling.read_namespaced_horizontal_pod_autoscaler(name=name, namespace=namespace)
        spec = getattr(hpa, "spec", None)
        status = getattr(hpa, "status", None)
        diagnostics = []
        current = getattr(status, "current_replicas", None)
        desired = getattr(status, "desired_replicas", None)
        if current is not None and desired is not None and current != desired:
            diagnostics.append(f"HPA current replicas {current} differ from desired replicas {desired}.")
        if not getattr(status, "current_metrics", None):
            diagnostics.append("HPA has no current metrics; check metrics-server availability and metric targets.")
        return {
            "success": True,
            "resource_type": "horizontalpodautoscaler",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(hpa),
                "scale_target_ref": {
                    "kind": getattr(getattr(spec, "scale_target_ref", None), "kind", None),
                    "name": getattr(getattr(spec, "scale_target_ref", None), "name", None),
                },
                "min_replicas": getattr(spec, "min_replicas", None),
                "max_replicas": getattr(spec, "max_replicas", None),
                "current_replicas": current,
                "desired_replicas": desired,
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
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="horizontalpodautoscaler", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)
