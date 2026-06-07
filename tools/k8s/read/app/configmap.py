from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import CORE_API, get_k8s_client


def read_configmap(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read ConfigMap metadata and key names without returning stored values."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'configmap'")
    try:
        core = get_k8s_client(api_type=CORE_API, cluster_id=cluster_id)
        configmap = core.read_namespaced_config_map(name=name, namespace=namespace)
        data = dict(getattr(configmap, "data", None) or {})
        binary_data = dict(getattr(configmap, "binary_data", None) or {})
        diagnostics = []
        if not data and not binary_data:
            diagnostics.append("ConfigMap has no data keys.")
        return {
            "success": True,
            "resource_type": "configmap",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(configmap),
                "data_keys": sorted(data.keys()),
                "binary_data_keys": sorted(binary_data.keys()),
            },
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="configmap", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)
