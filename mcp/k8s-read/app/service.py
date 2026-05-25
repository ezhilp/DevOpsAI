from typing import Any, cast
from kubernetes.client.models.v1_service import V1Service
from kubernetes.client.exceptions import ApiException

from app.connections import (
    get_k8s_client,
    CORE_API
)


def get_service_details(
    service_name: str,
    namespace: str,
    cluster_id: str | None = None
) -> dict[str, Any]:

    v1 = get_k8s_client(
        api_type=CORE_API,
        cluster_id=cluster_id
    )

    result: dict[str, Any] = {
        "success": False,
        "cluster_id": cluster_id,
        "service": None,
        "ports": [],
        "selector": {},
        "endpoints": [],
        "load_balancer": {}
    }

    try:

        service = cast(
            V1Service,
            v1.read_namespaced_service(
                name=service_name,
                namespace=namespace
            )
        )

        metadata = service.metadata
        spec = service.spec
        status = service.status

        ports = []

        for port in (spec.ports if spec and spec.ports else []):
            ports.append({
                "name": port.name,
                "protocol": port.protocol,
                "port": port.port,
                "target_port": str(port.target_port)
                if port.target_port else None,
                "node_port": port.node_port,
            })

        load_balancer = {
            "ingress": []
        }

        lb_ingress = (
            status.load_balancer.ingress
            if status
            and status.load_balancer
            and status.load_balancer.ingress
            else []
        )

        for item in lb_ingress:
            load_balancer["ingress"].append({
                "ip": item.ip,
                "hostname": item.hostname,
            })

        result = {
            "success": True,
            "cluster_id": cluster_id,
            "service": {
                "name": metadata.name if metadata else None,
                "namespace": metadata.namespace if metadata else None,
                "uid": metadata.uid if metadata else None,

                "labels": (
                    metadata.labels
                    if metadata and metadata.labels
                    else {}
                ),

                "annotations": (
                    metadata.annotations
                    if metadata and metadata.annotations
                    else {}
                ),

                "type": spec.type if spec else None,
                "cluster_ip": spec.cluster_ip if spec else None,
                "external_ips": (
                    spec.external_i_ps
                    if spec and spec.external_i_ps
                    else []
                ),

                "session_affinity": (
                    spec.session_affinity
                    if spec else None
                ),
            },

            "selector": (
                spec.selector
                if spec and spec.selector
                else {}
            ),

            "ports": ports,

            "load_balancer": load_balancer,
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