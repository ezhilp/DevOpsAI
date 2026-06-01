from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from app.pod import get_pod_details as fetch_pod_details, get_pod_deployment as fetch_pod_deployment
from app.node import get_node_details as fetch_node_details
from app.ingress import get_ingress_details as fetch_ingress_details
from app.service import get_service_details as fetch_service_details
from app.logger import get_logger
from typing import Any


# mcp = FastMCP("cluster-tools")
mcp = FastMCP(
    "mcp-k8s-read",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    )
)

logger = get_logger(__name__)

@mcp.tool(
        name="get_pod_details",
        description=(
            "Retrieve detailed read-only information for a Kubernetes pod, including "
            "status, labels, containers, owner references, and recent events. Use this "
            "when the user asks about a specific pod by pod name and namespace."
        ),
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_pod_details(
    namespace: str,
    pod_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Get Kubernetes pod details.

    Args:
        namespace: Kubernetes namespace.
        pod_name: Kubernetes pod name.
        cluster_id: Optional cluster id. If not provided, use the default cluster.
    """
    logger.info(
        "Received request to get details for pod '%s' in namespace '%s' on cluster '%s'",
        pod_name,
        namespace,
        cluster_id,
    )
    return fetch_pod_details(cluster_id=cluster_id, namespace=namespace, pod_name=pod_name)

@mcp.tool(
        name="get_pod_deployment",
        description=(
            "Find the Kubernetes Deployment that owns or manages a specific pod. Use "
            "this when the user gives a pod name and wants to know which Deployment it "
            "belongs to."
        ),
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_pod_deployment(
    namespace: str,
    pod_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Get the Kubernetes Deployment associated with a pod.

    Args:
        namespace: Kubernetes namespace.
        pod_name: Kubernetes pod name to trace through ReplicaSet ownership.
        cluster_id: Optional cluster id. If not provided, use the default cluster.
    """
    logger.info(
        "Received request to get deployment information for pod '%s' in namespace '%s' on cluster '%s'",
        pod_name,
        namespace,
        cluster_id,
    )
    return fetch_pod_deployment(cluster_id=cluster_id, namespace=namespace, pod_name=pod_name)

@mcp.tool(
        name="get_node_details",
        description=(
            "Retrieve read-only details for a Kubernetes node, including node status, "
            "capacity, allocatable resources, labels, taints, and conditions. Use this "
            "when the user asks about a specific node by node name."
        ),
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_node_details(
    node_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Get Kubernetes node details.

    Args:
        node_name: Kubernetes node name.
        cluster_id: Optional cluster id. If not provided, use the default cluster.
    """
    logger.info(
        "Received request to get details for node '%s' on cluster '%s'",
        node_name,
        cluster_id,
    )
    return fetch_node_details(cluster_id=cluster_id, node_name=node_name)

@mcp.tool(
        name="get_service_details",
        description=(
            "Retrieve read-only details for a Kubernetes Service, including type, "
            "cluster IP, ports, selectors, endpoints, and related metadata. Use this "
            "when the user asks about a specific service by service name and namespace."
        ),
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_service_details(
    namespace: str,
    service_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Get Kubernetes service details.

    Args:
        namespace: Kubernetes namespace.
        service_name: Kubernetes service name.
        cluster_id: Optional cluster id. If not provided, use the default cluster.
    """
    logger.info(
        "Received request to get details for service '%s' in namespace '%s' on cluster '%s'",
        service_name,
        namespace,
        cluster_id,
    )
    return fetch_service_details(cluster_id=cluster_id, namespace=namespace, service_name=service_name)

@mcp.tool(
        name="get_ingress_details",
        description=(
            "Retrieve read-only details for a Kubernetes Ingress, including hosts, "
            "paths, backend services, TLS configuration, annotations, and status. Use "
            "this when the user asks about a specific ingress by ingress name and namespace."
        ),
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_ingress_details(
    namespace: str,
    ingress_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Get Kubernetes ingress details.

    Args:
        namespace: Kubernetes namespace.
        ingress_name: Kubernetes ingress name.
        cluster_id: Optional cluster id. If not provided, use the default cluster.
    """
    logger.info(
        "Received request to get details for ingress '%s' in namespace '%s' on cluster '%s'",
        ingress_name,
        namespace,
        cluster_id,
    )
    return fetch_ingress_details(cluster_id=cluster_id, namespace=namespace, ingress_name=ingress_name)

app = mcp.streamable_http_app()
