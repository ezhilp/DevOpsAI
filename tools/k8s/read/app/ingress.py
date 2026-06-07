from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import NETWORKING_API, get_k8s_client


def read_ingress(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one Ingress with host, path, TLS, and backend service diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'ingress'")
    try:
        networking = get_k8s_client(api_type=NETWORKING_API, cluster_id=cluster_id)
        ingress = networking.read_namespaced_ingress(name=name, namespace=namespace)
        spec = getattr(ingress, "spec", None)
        rules = _rules(spec)
        diagnostics = []
        if not rules:
            diagnostics.append("Ingress has no HTTP rules.")
        for rule in rules:
            for path in rule["paths"]:
                if not path["service_name"]:
                    diagnostics.append(f"Ingress path {path['path']} has no backend service.")
        return {
            "success": True,
            "resource_type": "ingress",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(ingress),
                "ingress_class_name": getattr(spec, "ingress_class_name", None),
                "tls": [
                    {
                        "hosts": list(getattr(tls, "hosts", None) or []),
                        "secret_name": getattr(tls, "secret_name", None),
                    }
                    for tls in getattr(spec, "tls", None) or []
                ],
            },
            "rules": rules,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="ingress", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)


def _rules(spec: Any) -> list[dict[str, Any]]:
    rules = []
    for rule in getattr(spec, "rules", None) or []:
        paths = []
        for path in getattr(getattr(rule, "http", None), "paths", None) or []:
            service = getattr(getattr(path, "backend", None), "service", None)
            port = getattr(service, "port", None) if service else None
            paths.append(
                {
                    "path": getattr(path, "path", None),
                    "path_type": getattr(path, "path_type", None),
                    "service_name": getattr(service, "name", None) if service else None,
                    "service_port_name": getattr(port, "name", None) if port else None,
                    "service_port_number": getattr(port, "number", None) if port else None,
                }
            )
        rules.append({"host": getattr(rule, "host", None), "paths": paths})
    return rules
