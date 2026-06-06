from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import RBAC_API, get_k8s_client


def read_rolebinding(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one RoleBinding with role reference and compact subject summaries."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'rolebinding'")
    try:
        rbac = get_k8s_client(api_type=RBAC_API, cluster_id=cluster_id)
        rolebinding = rbac.read_namespaced_role_binding(name=name, namespace=namespace)
        role_ref = getattr(rolebinding, "role_ref", None)
        subjects = [_subject_summary(subject) for subject in getattr(rolebinding, "subjects", None) or []]
        diagnostics = []
        if not subjects:
            diagnostics.append("RoleBinding has no subjects and grants permissions to nobody.")
        if getattr(role_ref, "kind", None) == "ClusterRole":
            diagnostics.append("RoleBinding grants a ClusterRole within this namespace; verify scope and permissions.")
        return {
            "success": True,
            "resource_type": "rolebinding",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(rolebinding),
                "role_ref": {
                    "api_group": getattr(role_ref, "api_group", None),
                    "kind": getattr(role_ref, "kind", None),
                    "name": getattr(role_ref, "name", None),
                },
                "subject_count": len(subjects),
            },
            "subjects": subjects,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="rolebinding", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)


def _subject_summary(subject: Any) -> dict[str, Any]:
    return {
        "kind": getattr(subject, "kind", None),
        "name": getattr(subject, "name", None),
        "namespace": getattr(subject, "namespace", None),
    }
