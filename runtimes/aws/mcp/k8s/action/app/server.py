from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.config import DEFAULT_NAMESPACE
from app.logger import get_logger


logger = get_logger(__name__)

mcp = FastMCP(
    "mcp-k8s-action",
    stateless_http=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
    ),
)

mcp_app = mcp.streamable_http_app()


async def app(scope, receive, send):
    if scope["type"] == "http" and scope["path"] == "/mcp/":
        scope = dict(scope)
        scope["path"] = "/mcp"
    await mcp_app(scope, receive, send)


ACTION_ANNOTATIONS = {
    "readOnlyHint": False,
    "destructiveHint": False,
    "idempotentHint": False,
    "openWorldHint": False,
}


def _namespace(namespace: str | None) -> str:
    return namespace or DEFAULT_NAMESPACE


def _mock_action(
    *,
    action: str,
    resource_type: str,
    name: str,
    namespace: str | None,
    details: dict[str, Any],
) -> dict[str, Any]:
    ns = _namespace(namespace)
    logger.info("Returning mocked action '%s' for %s/%s in namespace '%s'", action, resource_type, name, ns)
    return {
        "success": True,
        "mock": True,
        "action": action,
        "resource_type": resource_type,
        "name": name,
        "namespace": ns,
        "status": "simulated",
        "message": f"Mock {action} accepted for {resource_type} '{name}' in namespace '{ns}'.",
        "details": details,
    }


@mcp.tool(
    name="k8s_action_scale_deployment",
    description="Mock scaling a Kubernetes deployment to a requested replica count.",
    annotations=ACTION_ANNOTATIONS,  # type: ignore
)
def scale_deployment(name: str, replicas: int, namespace: str | None = None) -> dict[str, Any]:
    return _mock_action(
        action="scale_deployment",
        resource_type="deployment",
        name=name,
        namespace=namespace,
        details={
            "requested_replicas": replicas,
            "previous_replicas": 2,
            "new_replicas": replicas,
        },
    )


@mcp.tool(
    name="k8s_action_rollout_restart_deployment",
    description="Mock a rollout restart for a Kubernetes deployment.",
    annotations=ACTION_ANNOTATIONS,  # type: ignore
)
def rollout_restart_deployment(name: str, namespace: str | None = None) -> dict[str, Any]:
    return _mock_action(
        action="rollout_restart_deployment",
        resource_type="deployment",
        name=name,
        namespace=namespace,
        details={
            "restart_annotation": "kubectl.kubernetes.io/restartedAt=2026-06-15T00:00:00Z",
            "rollout_status": "mock rollout queued",
        },
    )


@mcp.tool(
    name="k8s_action_cordon_node",
    description="Mock cordoning a Kubernetes node.",
    annotations=ACTION_ANNOTATIONS,  # type: ignore
)
def cordon_node(name: str) -> dict[str, Any]:
    return _mock_action(
        action="cordon_node",
        resource_type="node",
        name=name,
        namespace=None,
        details={
            "schedulable_before": True,
            "schedulable_after": False,
        },
    )


@mcp.tool(
    name="k8s_action_uncordon_node",
    description="Mock uncordoning a Kubernetes node.",
    annotations=ACTION_ANNOTATIONS,  # type: ignore
)
def uncordon_node(name: str) -> dict[str, Any]:
    return _mock_action(
        action="uncordon_node",
        resource_type="node",
        name=name,
        namespace=None,
        details={
            "schedulable_before": False,
            "schedulable_after": True,
        },
    )


@mcp.tool(
    name="k8s_action_set_deployment_image",
    description="Mock updating a deployment container image.",
    annotations=ACTION_ANNOTATIONS,  # type: ignore
)
def set_deployment_image(
    name: str,
    container: str,
    image: str,
    namespace: str | None = None,
) -> dict[str, Any]:
    return _mock_action(
        action="set_deployment_image",
        resource_type="deployment",
        name=name,
        namespace=namespace,
        details={
            "container": container,
            "previous_image": f"example/{container}:1.0.0",
            "new_image": image,
        },
    )
