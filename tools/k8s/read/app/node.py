from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import CORE_API, get_k8s_client


def read_node(name: str, namespace: str | None = None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one cluster-scoped Node with scheduling, capacity, and condition diagnostics."""
    try:
        core = get_k8s_client(api_type=CORE_API, cluster_id=cluster_id)
        node = core.read_node(name=name)
        spec = getattr(node, "spec", None)
        status = getattr(node, "status", None)
        conditions = _conditions(status)
        taints = _taints(spec)
        diagnostics = _node_diagnostics(spec, conditions, taints)
        return {
            "success": True,
            "resource_type": "node",
            "name": name,
            "namespace": None,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(node),
                "unschedulable": getattr(spec, "unschedulable", None),
                "pod_cidr": getattr(spec, "pod_cidr", None),
                "provider_id": getattr(spec, "provider_id", None),
                "capacity": dict(getattr(status, "capacity", None) or {}),
                "allocatable": dict(getattr(status, "allocatable", None) or {}),
                "addresses": {
                    getattr(address, "type", None): getattr(address, "address", None)
                    for address in getattr(status, "addresses", None) or []
                    if getattr(address, "type", None)
                },
                "node_info": _node_info(status),
            },
            "taints": taints,
            "conditions": conditions,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="node", name=name, namespace=None, cluster_id=cluster_id, exc=exc)


def _conditions(status: Any) -> list[dict[str, Any]]:
    return [
        {
            "type": getattr(condition, "type", None),
            "status": getattr(condition, "status", None),
            "reason": getattr(condition, "reason", None),
            "message": getattr(condition, "message", None),
        }
        for condition in getattr(status, "conditions", None) or []
    ]


def _taints(spec: Any) -> list[dict[str, Any]]:
    return [
        {
            "key": getattr(taint, "key", None),
            "value": getattr(taint, "value", None),
            "effect": getattr(taint, "effect", None),
        }
        for taint in getattr(spec, "taints", None) or []
    ]


def _node_info(status: Any) -> dict[str, Any]:
    node_info = getattr(status, "node_info", None)
    return {
        "os_image": getattr(node_info, "os_image", None),
        "kernel_version": getattr(node_info, "kernel_version", None),
        "kubelet_version": getattr(node_info, "kubelet_version", None),
        "container_runtime_version": getattr(node_info, "container_runtime_version", None),
        "architecture": getattr(node_info, "architecture", None),
        "operating_system": getattr(node_info, "operating_system", None),
    }


def _node_diagnostics(
    spec: Any,
    conditions: list[dict[str, Any]],
    taints: list[dict[str, Any]],
) -> list[str]:
    diagnostics = []
    if getattr(spec, "unschedulable", None):
        diagnostics.append("Node is marked unschedulable; new pods will not be scheduled here.")
    ready = next((condition for condition in conditions if condition["type"] == "Ready"), None)
    if ready and ready["status"] != "True":
        diagnostics.append(f"Node Ready condition is {ready['status']}: {ready['reason']} - {ready['message']}")
    for condition in conditions:
        if condition["type"] != "Ready" and condition["status"] == "True":
            diagnostics.append(f"Node condition {condition['type']} is True: {condition['reason']} - {condition['message']}")
    if taints:
        diagnostics.append("Node has taints; pods need matching tolerations to schedule here.")
    return diagnostics
