from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from app.pod import get_pod_details as fetch_pod_details, get_pod_deployment as fetch_pod_deployment
from app.node import get_node_details as fetch_node_details
from app.ingress import get_ingress_details as fetch_ingress_details
from app.service import get_service_details as fetch_service_details
from app.related import get_related_resources as fetch_related_resources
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


@mcp.tool(
        name="get_related_k8s_resources",
        description=(
            "Find Kubernetes resources associated with a known application resource. "
            "Given one resource kind, name, and namespace, returns related Services, "
            "Ingresses, Deployments, Pods, ReplicaSets, PVCs, and PVs by matching "
            "application labels, Helm release metadata, selectors, owner references, "
            "Ingress backend services, and PVC/PV claim references. Supported resource "
            "kinds include service, ingress, deployment, pod, replicaset, pvc, and pv."
        ),
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_related_k8s_resources(
    resource_kind: str,
    name: str,
    namespace: str | None = None,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Get Kubernetes resources associated with any supported source resource.

    Args:
        resource_kind: Source resource kind such as pod, service, ingress,
            deployment, replicaset, pvc, or pv.
        name: Source resource name.
        namespace: Kubernetes namespace for namespaced resources. PVs are
            cluster-scoped, so namespace can be omitted for pv.
        cluster_id: Optional cluster id. If not provided, use the default cluster.
    """
    logger.info(
        "Received request to get related resources for %s '%s' in namespace '%s' on cluster '%s'",
        resource_kind,
        name,
        namespace,
        cluster_id,
    )
    return fetch_related_resources(
        cluster_id=cluster_id,
        resource_kind=resource_kind,
        name=name,
        namespace=namespace,
    )


@mcp.tool(
        name="get_related_resources_for_pod",
        description="Find Services, Ingresses, Deployment, ReplicaSet, PVCs, and PVs associated with a pod.",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_related_resources_for_pod(
    namespace: str,
    pod_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    return get_related_k8s_resources("pod", pod_name, namespace, cluster_id)


@mcp.tool(
        name="get_related_resources_for_service",
        description="Find Ingresses, Deployments, Pods, ReplicaSets, PVCs, and PVs associated with a service.",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_related_resources_for_service(
    namespace: str,
    service_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    return get_related_k8s_resources("service", service_name, namespace, cluster_id)


@mcp.tool(
        name="get_related_resources_for_ingress",
        description="Find backend Services and related workloads, Pods, PVCs, and PVs associated with an ingress.",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_related_resources_for_ingress(
    namespace: str,
    ingress_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    return get_related_k8s_resources("ingress", ingress_name, namespace, cluster_id)


@mcp.tool(
        name="get_related_resources_for_deployment",
        description="Find Services, Ingresses, Pods, ReplicaSets, PVCs, and PVs associated with a deployment.",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_related_resources_for_deployment(
    namespace: str,
    deployment_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    return get_related_k8s_resources("deployment", deployment_name, namespace, cluster_id)


@mcp.tool(
        name="get_related_resources_for_replicaset",
        description="Find Deployment, Services, Ingresses, Pods, PVCs, and PVs associated with a ReplicaSet.",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_related_resources_for_replicaset(
    namespace: str,
    replicaset_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    return get_related_k8s_resources("replicaset", replicaset_name, namespace, cluster_id)


@mcp.tool(
        name="get_related_resources_for_pvc",
        description="Find Pods, workloads, Services, Ingresses, and PVs associated with a PersistentVolumeClaim.",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_related_resources_for_pvc(
    namespace: str,
    pvc_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    return get_related_k8s_resources("pvc", pvc_name, namespace, cluster_id)


@mcp.tool(
        name="get_related_resources_for_pv",
        description="Find PVCs and application resources associated with a PersistentVolume.",
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False
        } # type: ignore
    )
def get_related_resources_for_pv(
    pv_name: str,
    namespace: str | None = None,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    return get_related_k8s_resources("pv", pv_name, namespace, cluster_id)

app = mcp.streamable_http_app()
