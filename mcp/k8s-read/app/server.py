from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from app.requests import get_pod_request, get_node_request, get_ingress_request, get_service_request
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
        description="Retrieve details of a Kubernetes pod",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_pod_details(request: get_pod_request) -> dict[str, Any]:
    logger.info(
        "Received request to get details for pod '%s' in namespace '%s' on cluster '%s'",
        request.pod_name,
        request.namespace,
        request.cluster_id,
    )
    return fetch_pod_details(cluster_id=request.cluster_id,namespace=request.namespace, pod_name=request.pod_name)

@mcp.tool(
        name="get_pod_deployment",
        description="Retrieve deployment information for a Kubernetes pod",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_pod_deployment(request: get_pod_request) -> dict[str, Any]:
    logger.info(
        "Received request to get deployment information for pod '%s' in namespace '%s' on cluster '%s'",
        request.pod_name,
        request.namespace,
        request.cluster_id,
    )
    return fetch_pod_deployment(cluster_id=request.cluster_id, namespace=request.namespace, pod_name=request.pod_name)

@mcp.tool(
        name="get_node_details",
        description="Retrieve details of a Kubernetes node",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_node_details(request: get_node_request) -> dict[str, Any]:
    logger.info(
        "Received request to get details for node '%s' on cluster '%s'",
        request.node_name,
        request.cluster_id,
    )
    # return {"node_name": request.node_name, "cluster_id": request.cluster_id}
    return fetch_node_details(cluster_id=request.cluster_id, node_name=request.node_name)

@mcp.tool(
        name="get_service_details",
        description="Retrieve details of a Kubernetes service",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_service_details(request: get_service_request) -> dict[str, Any]:
    logger.info(
        "Received request to get details for service '%s' in namespace '%s' on cluster '%s'",
        request.service_name,
        request.namespace,
        request.cluster_id,
    )
    return fetch_service_details(cluster_id=request.cluster_id, namespace=request.namespace, service_name=request.service_name)

@mcp.tool(
        name="get_ingress_details",
        description="Retrieve details of a Kubernetes ingress",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_ingress_details(request: get_ingress_request) -> dict[str, Any]:
    logger.info(
        "Received request to get details for ingress '%s' in namespace '%s' on cluster '%s'",
        request.ingress_name,
        request.namespace,
        request.cluster_id,
    )
    return fetch_ingress_details(cluster_id=request.cluster_id, namespace=request.namespace, ingress_name=request.ingress_name)

app = mcp.streamable_http_app()