from typing import Any, cast
from kubernetes.client.models.v1_node import V1Node
from kubernetes.client.exceptions import ApiException
from app.connections import get_k8s_client

# =========================
# NODE DETAILS
# =========================
def get_node_details(node_name: str, 
                    cluster_id: str | None= None) -> dict[str, Any]:

    v1 = get_k8s_client()

    result: dict[str, Any] = {
            "success": False,
            "cluster_id": cluster_id,
            "pod": None,
            "containers": [],
            "events": []
        }

    try:
        node = cast(
            V1Node,
            v1.read_node(name=node_name)
        )

        node_status = node.status
        capacity = node_status.capacity if node_status and node_status.capacity else {}
        allocatable = (
            node_status.allocatable
            if node_status and node_status.allocatable
            else {}
        )

        conditions = []
        for condition in (node.status.conditions if node.status else []):
            conditions.append({
                "type": condition.type,
                "status": condition.status,
                "reason": condition.reason,
                "message": condition.message
            })

        addresses = {}
        for address in (node.status.addresses if node.status else []):
            addresses[address.type] = address.address

        node_status = node.status
        node_info = node_status.node_info if node_status else None
        metadata = node.metadata

        result = {
            "name": metadata.name if metadata else None,
            "uid": metadata.uid if metadata else None,
            "labels": metadata.labels if metadata else {},
            "annotations": metadata.annotations if metadata else {},
            "node_info": {
                "os_image": node_info.os_image if node_info else None,
                "kernel_version": node_info.kernel_version if node_info else None,
                "kubelet_version": node_info.kubelet_version if node_info else None,
                "container_runtime_version": (
                    node_info.container_runtime_version if node_info else None
                ),
                "architecture": node_info.architecture if node_info else None,
                "operating_system": node_info.operating_system if node_info else None,
            },
            "addresses": addresses,
            "capacity": {
                "cpu": capacity.get("cpu"),
                "memory": capacity.get("memory"),
                "pods": capacity.get("pods"),
            },
            "allocatable": {
                "cpu": allocatable.get("cpu"),
                "memory": allocatable.get("memory"),
                "pods": allocatable.get("pods"),
            },
            "conditions": conditions,
        }

    except ApiException as e:
        result["error"] = {
            "type": type(e).__name__,
            "message": str(e),
        }

    except Exception as e:
        result["error"] = {
            "type": type(e).__name__,
            "message": str(e),
        }

    return result