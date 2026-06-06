from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import RBAC_API, get_k8s_client


def read_role(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one Role with compact RBAC rule summaries for authorization debugging."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'role'")
    try:
        rbac = get_k8s_client(api_type=RBAC_API, cluster_id=cluster_id)
        role = rbac.read_namespaced_role(name=name, namespace=namespace)
        rules = [_rule_summary(rule) for rule in getattr(role, "rules", None) or []]
        diagnostics = []
        for rule in rules:
            if "*" in rule["verbs"] or "*" in rule["resources"]:
                diagnostics.append("Role contains wildcard verbs or resources; verify this is intended.")
                break
        return {
            "success": True,
            "resource_type": "role",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(role),
                "rule_count": len(rules),
            },
            "rules": rules,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="role", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)


def _rule_summary(rule: Any) -> dict[str, Any]:
    return {
        "api_groups": list(getattr(rule, "api_groups", None) or []),
        "resources": list(getattr(rule, "resources", None) or []),
        "verbs": list(getattr(rule, "verbs", None) or []),
        "resource_names_count": len(getattr(rule, "resource_names", None) or []),
        "non_resource_urls_count": len(getattr(rule, "non_resource_urls", None) or []),
    }
