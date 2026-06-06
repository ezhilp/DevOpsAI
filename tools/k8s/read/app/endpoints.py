from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import CORE_API, get_k8s_client


def read_endpoints(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read Endpoints readiness, addresses, and exposed backend ports for a Service."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'endpoints'")
    try:
        core = get_k8s_client(api_type=CORE_API, cluster_id=cluster_id)
        endpoints = core.read_namespaced_endpoints(name=name, namespace=namespace)
        subsets = []
        ready_count = 0
        not_ready_count = 0
        for subset in getattr(endpoints, "subsets", None) or []:
            ready = [getattr(address, "ip", None) for address in getattr(subset, "addresses", None) or []]
            not_ready = [getattr(address, "ip", None) for address in getattr(subset, "not_ready_addresses", None) or []]
            ready_count += len([ip for ip in ready if ip])
            not_ready_count += len([ip for ip in not_ready if ip])
            subsets.append(
                {
                    "ready_addresses": [ip for ip in ready if ip],
                    "not_ready_addresses": [ip for ip in not_ready if ip],
                    "ports": [
                        {
                            "name": getattr(port, "name", None),
                            "port": getattr(port, "port", None),
                            "protocol": getattr(port, "protocol", None),
                        }
                        for port in getattr(subset, "ports", None) or []
                    ],
                }
            )
        diagnostics = []
        if ready_count == 0:
            diagnostics.append("Endpoints has no ready addresses; service traffic will not reach pods.")
        if not_ready_count:
            diagnostics.append(f"Endpoints has {not_ready_count} not-ready address(es).")
        return {
            "success": True,
            "resource_type": "endpoints",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": metadata_summary(endpoints),
            "subsets": subsets,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="endpoints", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)
