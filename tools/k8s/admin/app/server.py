from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.logger import get_logger
from app.resources import (
    SUPPORTED_RESOURCE_TYPES,
    delete_resource as delete_k8s_resource,
    patch_resource as patch_k8s_resource,
)


RESOURCE_ALIAS_DESCRIPTION = (
    "Supported resource_type values and aliases: "
    "pod/po, deployment/deploy, replicaset/rs, service/svc, ingress/ing, "
    "persistentvolume/pv, persistentvolumeclaim/pvc, statefulset/sts, "
    "daemonset/ds, job, cronjob/cj, configmap/cm, secret, "
    "serviceaccount/sa, role, rolebinding/rb, "
    "horizontalpodautoscaler/hpa. "
    "Natural language names also map where common: service means svc, "
    "replica set means rs, stateful set means sts, daemon set means ds, "
    "persistent volume means pv, persistent volume claim means pvc, "
    "service account means sa, role binding means rb, and horizontal pod "
    "autoscaler means hpa."
)

PATCH_JSON_DESCRIPTION = (
    "patch_json must be a JSON object/dict, not a string. Examples: "
    "add or update labels with {'metadata': {'labels': {'team': 'platform'}}}; "
    "update deployment replicas with {'spec': {'replicas': 3}}; "
    "patch a service selector with {'spec': {'selector': {'app': 'api'}}}; "
    "patch an HPA with {'spec': {'minReplicas': 2, 'maxReplicas': 10}}."
)


mcp = FastMCP(
    "mcp-k8s-admin",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
    ),
)

logger = get_logger(__name__)


@mcp.tool(
    name="admin_delete_resource",
    description=(
        "Delete a Kubernetes resource by type, name, and optional namespace. "
        "Namespace is required for namespaced resources and must be omitted for "
        f"cluster-scoped persistent volumes. {RESOURCE_ALIAS_DESCRIPTION}"
    ),
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },  # type: ignore
)
def admin_delete_resource(
    resource_type: str,
    name: str,
    namespace: str | None = None,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Delete a Kubernetes resource.

    Args:
        resource_type: Resource type or alias. Examples: service/svc,
            replicaset/rs, statefulset/sts, horizontalpodautoscaler/hpa.
        name: Resource name.
        namespace: Namespace for namespaced resources. Not used for persistentvolume/pv.
        cluster_id: Optional cluster id. If provided, uses the matching kube context.
    """
    logger.info(
        "Received request to delete resource '%s/%s' in namespace '%s' on cluster '%s'",
        resource_type,
        name,
        namespace,
        cluster_id,
    )
    return delete_k8s_resource(
        resource_type=resource_type,
        name=name,
        namespace=namespace,
        cluster_id=cluster_id,
    )


@mcp.tool(
    name="admin_patch_resource",
    description=(
        "Patch a Kubernetes resource by type, name, namespace, and patch JSON. "
        f"{PATCH_JSON_DESCRIPTION} "
        "Namespace is required for namespaced resources and must be omitted for "
        f"cluster-scoped persistent volumes. {RESOURCE_ALIAS_DESCRIPTION}"
    ),
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },  # type: ignore
)
def admin_patch_resource(
    resource_type: str,
    name: str,
    patch_json: dict[str, Any],
    namespace: str | None = None,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Patch a Kubernetes resource.

    Args:
        resource_type: Resource type or alias. Examples: service/svc,
            replicaset/rs, statefulset/sts, horizontalpodautoscaler/hpa.
        name: Resource name.
        patch_json: Patch body as a JSON object, for example:
            {"metadata": {"labels": {"team": "platform"}}}
            {"spec": {"replicas": 3}}
            {"spec": {"minReplicas": 2, "maxReplicas": 10}}
        namespace: Namespace for namespaced resources. Not used for persistentvolume/pv.
        cluster_id: Optional cluster id. If provided, uses the matching kube context.
    """
    logger.info(
        "Received request to patch resource '%s/%s' in namespace '%s' on cluster '%s'",
        resource_type,
        name,
        namespace,
        cluster_id,
    )
    return patch_k8s_resource(
        resource_type=resource_type,
        name=name,
        namespace=namespace,
        cluster_id=cluster_id,
        patch_json=patch_json,
    )


@mcp.tool(
    name="admin_list_supported_resource_types",
    description=(
        "List resource_type values and aliases accepted by admin_delete_resource and "
        "admin_patch_resource. Use this when deciding how user phrases map to Kubernetes "
        "resource type names, for example service to svc or horizontal pod autoscaler to hpa."
    ),
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },  # type: ignore
)
def admin_list_supported_resource_types() -> dict[str, tuple[str, ...]]:
    return SUPPORTED_RESOURCE_TYPES


app = mcp.streamable_http_app()
