from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import CORE_API, get_k8s_client


def read_persistentvolume(name: str, namespace: str | None = None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one cluster-scoped PersistentVolume with binding and capacity diagnostics."""
    try:
        core = get_k8s_client(api_type=CORE_API, cluster_id=cluster_id)
        pv = core.read_persistent_volume(name=name)
        spec = getattr(pv, "spec", None)
        status = getattr(pv, "status", None)
        claim_ref = getattr(spec, "claim_ref", None)
        diagnostics = []
        if getattr(status, "phase", None) not in {None, "Bound", "Available"}:
            diagnostics.append(f"PersistentVolume phase is {getattr(status, 'phase', None)}.")
        return {
            "success": True,
            "resource_type": "persistentvolume",
            "name": name,
            "namespace": None,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(pv),
                "phase": getattr(status, "phase", None),
                "storage_class_name": getattr(spec, "storage_class_name", None),
                "capacity": dict(getattr(spec, "capacity", None) or {}),
                "access_modes": list(getattr(spec, "access_modes", None) or []),
                "claim": {
                    "namespace": getattr(claim_ref, "namespace", None) if claim_ref else None,
                    "name": getattr(claim_ref, "name", None) if claim_ref else None,
                },
            },
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="persistentvolume", name=name, namespace=None, cluster_id=cluster_id, exc=exc)
