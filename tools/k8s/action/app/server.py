from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.deployment import rollout_restart as restart_deployment
from app.deployment import scale_deployment as update_deployment_scale
from app.logger import get_logger


mcp = FastMCP(
    "mcp-k8s-action",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
    ),
)

logger = get_logger(__name__)


@mcp.tool(
    name="action_scale_deployment",
    description=(
        "Scale a Kubernetes Deployment by setting its replica count. Use this only "
        "when the user explicitly asks to change the number of replicas for a "
        "specific deployment in a namespace."
    ),
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": True,
        "openWorldHint": False,
    },  # type: ignore
)
def action_scale_deployment(
    namespace: str,
    deployment_name: str,
    replica_count: int,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Scale a Kubernetes deployment.

    Args:
        namespace: Kubernetes namespace.
        deployment_name: Kubernetes deployment name.
        replica_count: Desired number of replicas. Must be 0 or greater.
        cluster_id: Optional cluster id. If provided, uses the matching kube context.
    """
    logger.info(
        "Received request to scale deployment '%s' in namespace '%s' to '%s' replicas on cluster '%s'",
        deployment_name,
        namespace,
        replica_count,
        cluster_id,
    )
    return update_deployment_scale(
        cluster_id=cluster_id,
        namespace=namespace,
        deployment_name=deployment_name,
        replica_count=replica_count,
    )


@mcp.tool(
    name="action_rollout_restart",
    description=(
        "Restart a Kubernetes Deployment by patching the pod template restart "
        "annotation. Use this only when the user explicitly asks to restart or "
        "roll out a specific deployment in a namespace."
    ),
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },  # type: ignore
)
def action_rollout_restart(
    namespace: str,
    deployment_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Restart a Kubernetes deployment rollout.

    Args:
        namespace: Kubernetes namespace.
        deployment_name: Kubernetes deployment name.
        cluster_id: Optional cluster id. If provided, uses the matching kube context.
    """
    logger.info(
        "Received request to restart deployment '%s' in namespace '%s' on cluster '%s'",
        deployment_name,
        namespace,
        cluster_id,
    )
    return restart_deployment(
        cluster_id=cluster_id,
        namespace=namespace,
        deployment_name=deployment_name,
    )


app = mcp.streamable_http_app()
