from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import CORE_API, get_k8s_client


def read_serviceaccount(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one ServiceAccount without exposing referenced Secret names or token data."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'serviceaccount'")
    try:
        core = get_k8s_client(api_type=CORE_API, cluster_id=cluster_id)
        serviceaccount = core.read_namespaced_service_account(name=name, namespace=namespace)
        secrets = list(getattr(serviceaccount, "secrets", None) or [])
        image_pull_secrets = list(getattr(serviceaccount, "image_pull_secrets", None) or [])
        diagnostics = []
        if getattr(serviceaccount, "automount_service_account_token", None) is True:
            diagnostics.append("ServiceAccount automounts API tokens; verify pods using it need Kubernetes API access.")
        return {
            "success": True,
            "resource_type": "serviceaccount",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(serviceaccount),
                "automount_service_account_token": getattr(serviceaccount, "automount_service_account_token", None),
                "secret_ref_count": len(secrets),
                "image_pull_secret_ref_count": len(image_pull_secrets),
            },
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="serviceaccount", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)
