from __future__ import annotations

from typing import Any

from app.common import container_ports, labels_match, metadata_summary, object_error, safe_items
from app.connections import CORE_API, get_k8s_client


def read_service(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one Service with selector, endpoint readiness, and targetPort mismatch diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'service'")
    try:
        core = get_k8s_client(api_type=CORE_API, cluster_id=cluster_id)
        service = core.read_namespaced_service(name=name, namespace=namespace)
        endpoints = core.read_namespaced_endpoints(name=name, namespace=namespace)
        pods = safe_items(core.list_namespaced_pod(namespace=namespace))
        spec = getattr(service, "spec", None)
        selector = dict(getattr(spec, "selector", None) or {})
        matched_pods = [pod for pod in pods if labels_match(dict(getattr(getattr(pod, "metadata", None), "labels", None) or {}), selector)]
        ports = _service_ports(spec)
        diagnostics = _service_diagnostics(name, selector, ports, endpoints, matched_pods)
        return {
            "success": True,
            "resource_type": "service",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(service),
                "type": getattr(spec, "type", None),
                "cluster_ip": getattr(spec, "cluster_ip", None),
                "selector": selector,
            },
            "ports": ports,
            "endpoints": _endpoint_summary(endpoints),
            "associated_resources": {
                "pods": [
                    {
                        "name": getattr(getattr(pod, "metadata", None), "name", None),
                        "phase": getattr(getattr(pod, "status", None), "phase", None),
                    }
                    for pod in matched_pods
                ]
            },
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="service", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)


def _service_ports(spec: Any) -> list[dict[str, Any]]:
    return [
        {
            "name": getattr(port, "name", None),
            "protocol": getattr(port, "protocol", None),
            "port": getattr(port, "port", None),
            "target_port": str(getattr(port, "target_port", None)) if getattr(port, "target_port", None) is not None else None,
        }
        for port in getattr(spec, "ports", None) or []
    ]


def _endpoint_summary(endpoints: Any) -> dict[str, Any]:
    ready = []
    not_ready = []
    ports = []
    for subset in getattr(endpoints, "subsets", None) or []:
        ready.extend(getattr(address, "ip", None) for address in getattr(subset, "addresses", None) or [])
        not_ready.extend(getattr(address, "ip", None) for address in getattr(subset, "not_ready_addresses", None) or [])
        ports.extend(
            {
                "name": getattr(port, "name", None),
                "port": getattr(port, "port", None),
                "protocol": getattr(port, "protocol", None),
            }
            for port in getattr(subset, "ports", None) or []
        )
    return {
        "ready_addresses": [ip for ip in ready if ip],
        "not_ready_addresses": [ip for ip in not_ready if ip],
        "ports": ports,
    }


def _service_diagnostics(
    name: str,
    selector: dict[str, str],
    ports: list[dict[str, Any]],
    endpoints: Any,
    pods: list[Any],
) -> list[str]:
    diagnostics = []
    if not selector:
        diagnostics.append(f"Service {name} has no selector; traffic depends on manually managed endpoints.")
    if selector and not pods:
        diagnostics.append(f"Service {name} selector does not match any pods.")
    endpoint_summary = _endpoint_summary(endpoints)
    if not endpoint_summary["ready_addresses"]:
        diagnostics.append(f"Service {name} has no ready endpoint addresses.")
    pod_ports = {port for pod in pods for port in container_ports(list(getattr(getattr(pod, "spec", None), "containers", None) or []))}
    for port in ports:
        target = port["target_port"]
        if target and pods and target not in pod_ports:
            diagnostics.append(f"Service targetPort {target} does not match matched pod container ports {sorted(pod_ports)}.")
    return diagnostics
