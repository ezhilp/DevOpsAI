from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.logger import get_logger
from app.resources import list_supported_resource_types as fetch_supported_resource_types
from app.resources import read_resource as fetch_resource


mcp = FastMCP(
    "mcp-k8s-read",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    )
)

logger = get_logger(__name__)


@mcp.tool(
    name="read_get_resource_details",
    description=(
        "Read a supported Kubernetes resource by resource_type, name, namespace, and "
        "optional cluster_id. Returns compact troubleshooting data for pods, "
        "nodes, deployments, replicasets, services, statefulsets, HPAs, configmaps, ingresses, endpoints, "
        "DaemonSets, Jobs, CronJobs, ServiceAccounts, Roles, RoleBindings, PVs, and "
        "PVCs. Sensitive resources such as secrets are intentionally not supported."
    ),
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },  # type: ignore
)
def read_get_resource_details(
    resource_type: str,
    name: str,
    namespace: str | None = None,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """Read a supported Kubernetes resource through the shared dispatcher."""
    logger.info(
        "Received request to get resource details for type '%s' name '%s' namespace '%s' cluster '%s'",
        resource_type,
        name,
        namespace,
        cluster_id,
    )
    return fetch_resource(
        resource_type=resource_type,
        name=name,
        namespace=namespace,
        cluster_id=cluster_id,
    )


@mcp.tool(
    name="read_list_supported_resource_types",
    description="List Kubernetes resource types and aliases supported by read_get_resource_details.",
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },  # type: ignore
)
def read_list_supported_resource_types() -> dict[str, tuple[str, ...]]:
    """Return supported non-sensitive resource types and aliases."""
    return fetch_supported_resource_types()


app = mcp.streamable_http_app()
