from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import CORE_API, get_k8s_client


def read_persistentvolumeclaim(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one PersistentVolumeClaim with binding, request, and volume diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'persistentvolumeclaim'")
    try:
        core = get_k8s_client(api_type=CORE_API, cluster_id=cluster_id)
        pvc = core.read_namespaced_persistent_volume_claim(name=name, namespace=namespace)
        spec = getattr(pvc, "spec", None)
        status = getattr(pvc, "status", None)
        diagnostics = []
        if getattr(status, "phase", None) != "Bound":
            diagnostics.append(f"PersistentVolumeClaim phase is {getattr(status, 'phase', None)}; pods using it may not start.")
        return {
            "success": True,
            "resource_type": "persistentvolumeclaim",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(pvc),
                "phase": getattr(status, "phase", None),
                "storage_class_name": getattr(spec, "storage_class_name", None),
                "volume_name": getattr(spec, "volume_name", None),
                "access_modes": list(getattr(spec, "access_modes", None) or []),
                "requests": dict(getattr(getattr(spec, "resources", None), "requests", None) or {}),
            },
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="persistentvolumeclaim", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)
