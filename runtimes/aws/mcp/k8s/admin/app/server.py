from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.config import DEFAULT_NAMESPACE
from app.logger import get_logger


logger = get_logger(__name__)

mcp = FastMCP(
    "mcp-k8s-admin",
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


ADMIN_ANNOTATIONS = {
    "readOnlyHint": False,
    "destructiveHint": True,
    "idempotentHint": False,
    "openWorldHint": False,
}


def _namespace(namespace: str | None) -> str:
    return namespace or DEFAULT_NAMESPACE


def _mock_admin(
    *,
    action: str,
    resource_type: str,
    name: str,
    namespace: str | None,
    details: dict[str, Any],
) -> dict[str, Any]:
    ns = _namespace(namespace)
    logger.info("Returning mocked admin action '%s' for %s/%s in namespace '%s'", action, resource_type, name, ns)
    return {
        "success": True,
        "mock": True,
        "privileged": True,
        "action": action,
        "resource_type": resource_type,
        "name": name,
        "namespace": ns,
        "status": "simulated",
        "message": f"Mock privileged {action} accepted for {resource_type} '{name}' in namespace '{ns}'.",
        "details": details,
    }


@mcp.tool(
    name="k8s_admin_delete_resource",
    description="Mock deleting a Kubernetes resource.",
    annotations=ADMIN_ANNOTATIONS,  # type: ignore
)
def delete_resource(resource_type: str, name: str, namespace: str | None = None) -> dict[str, Any]:
    return _mock_admin(
        action="delete_resource",
        resource_type=resource_type,
        name=name,
        namespace=namespace,
        details={
            "deleted": True,
            "grace_period_seconds": 30,
        },
    )


@mcp.tool(
    name="k8s_admin_patch_resource",
    description="Mock patching a Kubernetes resource.",
    annotations=ADMIN_ANNOTATIONS,  # type: ignore
)
def patch_resource(
    resource_type: str,
    name: str,
    patch: dict[str, Any],
    namespace: str | None = None,
) -> dict[str, Any]:
    return _mock_admin(
        action="patch_resource",
        resource_type=resource_type,
        name=name,
        namespace=namespace,
        details={
            "patch_type": "merge",
            "patch": patch,
            "patched": True,
        },
    )


@mcp.tool(
    name="k8s_admin_apply_manifest",
    description="Mock applying a Kubernetes manifest.",
    annotations=ADMIN_ANNOTATIONS,  # type: ignore
)
def apply_manifest(manifest: dict[str, Any], namespace: str | None = None) -> dict[str, Any]:
    kind = str(manifest.get("kind") or "Unknown")
    metadata = manifest.get("metadata") if isinstance(manifest.get("metadata"), dict) else {}
    name = str(metadata.get("name") or "unnamed")
    return _mock_admin(
        action="apply_manifest",
        resource_type=kind.lower(),
        name=name,
        namespace=namespace or metadata.get("namespace"),
        details={
            "server_side_apply": True,
            "manifest_kind": kind,
            "manifest_name": name,
            "applied": True,
        },
    )


@mcp.tool(
    name="k8s_admin_create_namespace",
    description="Mock creating a Kubernetes namespace.",
    annotations=ADMIN_ANNOTATIONS,  # type: ignore
)
def create_namespace(name: str) -> dict[str, Any]:
    return _mock_admin(
        action="create_namespace",
        resource_type="namespace",
        name=name,
        namespace=name,
        details={
            "labels": {"managed-by": "devopsai-mock"},
            "created": True,
        },
    )


@mcp.tool(
    name="k8s_admin_update_rbac",
    description="Mock creating or updating RBAC objects.",
    annotations=ADMIN_ANNOTATIONS,  # type: ignore
)
def update_rbac(
    subject: str,
    role: str,
    namespace: str | None = None,
) -> dict[str, Any]:
    return _mock_admin(
        action="update_rbac",
        resource_type="rolebinding",
        name=f"{subject}-{role}",
        namespace=namespace,
        details={
            "subject": subject,
            "role": role,
            "binding_created": True,
        },
    )
