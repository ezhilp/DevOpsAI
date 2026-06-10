from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import Context, FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.auth import decode_tool_token, extract_bearer_token
from app.config import APP_NAME, PROCESS_TOOL_CONTEXT
from app.logger import get_logger
from app.models import TokenContext
from app.services.tool_gateway import authorize_and_invoke_tool, invoke_tool


logger = get_logger(__name__)

mcp = FastMCP(
    APP_NAME,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
    ),
)


def _authorization_header(ctx: Context, *, required: bool = True) -> str | None:
    logger.info("Entering _authorization_header")
    request = ctx.request_context.request
    if request is None or not hasattr(request, "headers"):
        logger.error("Missing MCP HTTP request context")
        raise ValueError("Missing MCP HTTP request context")

    authorization = request.headers.get("Authorization")
    if required and not authorization:
        logger.error("Missing Authorization bearer token")
        raise ValueError("Missing Authorization bearer token")
    logger.info("Exiting _authorization_header")
    return authorization


def _token_context(authorization: str) -> TokenContext:
    logger.info("Entering _token_context")
    token = extract_bearer_token(authorization)
    if not token:
        logger.error("Missing Authorization bearer token")
        raise ValueError("Missing Authorization bearer token")
    token_context = decode_tool_token(token)
    logger.info("Exiting _token_context")
    return token_context


async def _authorize_and_invoke(
    *,
    tool_name: str,
    parameters: dict[str, Any],
    ctx: Context,
) -> dict[str, Any]:
    logger.info("Entering _authorize_and_invoke for tool '%s'", tool_name)
    authorization = _authorization_header(ctx, required=PROCESS_TOOL_CONTEXT)
    if not PROCESS_TOOL_CONTEXT:
        logger.info("Invoking tool '%s' without gateway context processing", tool_name)
        result = await invoke_tool(
            tool_name=tool_name,
            parameters=parameters,
            authorization_header=authorization,
        )
        logger.info("Exiting _authorize_and_invoke for tool '%s'", tool_name)
        return result

    if authorization is None:
        logger.error("Missing Authorization bearer token for tool '%s'", tool_name)
        raise ValueError("Missing Authorization bearer token")
    result = await authorize_and_invoke_tool(
        tool_name=tool_name,
        parameters=parameters,
        token_context=_token_context(authorization),
        authorization_header=authorization,
    )
    logger.info("Exiting _authorize_and_invoke for tool '%s'", tool_name)
    return result


@mcp.tool(
    name="read_get_resource_details",
    description=(
        "Read a supported Kubernetes resource by resource_type, name, namespace, and "
        "optional cluster_id through the OPA-authorized agent gateway."
    ),
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },  # type: ignore
)
async def read_get_resource_details(
    resource_type: str,
    name: str,
    namespace: str | None = None,
    cluster_id: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    logger.info(
        "Entering read_get_resource_details for resource_type='%s' name='%s' namespace='%s' cluster='%s'",
        resource_type,
        name,
        namespace,
        cluster_id,
    )
    if ctx is None:
        logger.error("Missing MCP request context for read_get_resource_details")
        raise ValueError("Missing MCP request context")
    result = await _authorize_and_invoke(
        tool_name="read_get_resource_details",
        parameters={
            "resource_type": resource_type,
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
        },
        ctx=ctx,
    )
    logger.info("Exiting read_get_resource_details")
    return result


@mcp.tool(
    name="read_list_supported_resource_types",
    description="List Kubernetes resource types and aliases supported by the authorized gateway.",
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },  # type: ignore
)
async def read_list_supported_resource_types(
    ctx: Context | None = None,
) -> dict[str, Any]:
    logger.info("Entering read_list_supported_resource_types")
    if ctx is None:
        logger.error("Missing MCP request context for read_list_supported_resource_types")
        raise ValueError("Missing MCP request context")
    result = await _authorize_and_invoke(
        tool_name="read_list_supported_resource_types",
        parameters={},
        ctx=ctx,
    )
    logger.info("Exiting read_list_supported_resource_types")
    return result


@mcp.tool(
    name="action_scale_deployment",
    description=(
        "Scale a Kubernetes Deployment by setting its replica count through the "
        "OPA-authorized agent gateway."
    ),
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": True,
        "openWorldHint": False,
    },  # type: ignore
)
async def action_scale_deployment(
    namespace: str,
    deployment_name: str,
    replica_count: int,
    cluster_id: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    logger.info(
        "Entering action_scale_deployment for deployment='%s' namespace='%s' replicas='%s' cluster='%s'",
        deployment_name,
        namespace,
        replica_count,
        cluster_id,
    )
    if ctx is None:
        logger.error("Missing MCP request context for action_scale_deployment")
        raise ValueError("Missing MCP request context")
    result = await _authorize_and_invoke(
        tool_name="action_scale_deployment",
        parameters={
            "namespace": namespace,
            "deployment_name": deployment_name,
            "replica_count": replica_count,
            "cluster_id": cluster_id,
        },
        ctx=ctx,
    )
    logger.info("Exiting action_scale_deployment")
    return result


@mcp.tool(
    name="action_rollout_restart",
    description=(
        "Restart a Kubernetes Deployment by patching the pod template restart "
        "annotation through the OPA-authorized agent gateway."
    ),
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },  # type: ignore
)
async def action_rollout_restart(
    namespace: str,
    deployment_name: str,
    cluster_id: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    logger.info(
        "Entering action_rollout_restart for deployment='%s' namespace='%s' cluster='%s'",
        deployment_name,
        namespace,
        cluster_id,
    )
    if ctx is None:
        logger.error("Missing MCP request context for action_rollout_restart")
        raise ValueError("Missing MCP request context")
    result = await _authorize_and_invoke(
        tool_name="action_rollout_restart",
        parameters={
            "namespace": namespace,
            "deployment_name": deployment_name,
            "cluster_id": cluster_id,
        },
        ctx=ctx,
    )
    logger.info("Exiting action_rollout_restart")
    return result


@mcp.tool(
    name="admin_delete_resource",
    description=(
        "Delete a Kubernetes resource by type, name, and optional namespace through "
        "the OPA-authorized agent gateway."
    ),
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },  # type: ignore
)
async def admin_delete_resource(
    resource_type: str,
    name: str,
    namespace: str | None = None,
    cluster_id: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    logger.info(
        "Entering admin_delete_resource for resource_type='%s' name='%s' namespace='%s' cluster='%s'",
        resource_type,
        name,
        namespace,
        cluster_id,
    )
    if ctx is None:
        logger.error("Missing MCP request context for admin_delete_resource")
        raise ValueError("Missing MCP request context")
    result = await _authorize_and_invoke(
        tool_name="admin_delete_resource",
        parameters={
            "resource_type": resource_type,
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
        },
        ctx=ctx,
    )
    logger.info("Exiting admin_delete_resource")
    return result


@mcp.tool(
    name="admin_patch_resource",
    description=(
        "Patch a Kubernetes resource by type, name, namespace, and patch JSON through "
        "the OPA-authorized agent gateway."
    ),
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },  # type: ignore
)
async def admin_patch_resource(
    resource_type: str,
    name: str,
    patch_json: dict[str, Any],
    namespace: str | None = None,
    cluster_id: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    logger.info(
        "Entering admin_patch_resource for resource_type='%s' name='%s' namespace='%s' cluster='%s'",
        resource_type,
        name,
        namespace,
        cluster_id,
    )
    if ctx is None:
        logger.error("Missing MCP request context for admin_patch_resource")
        raise ValueError("Missing MCP request context")
    result = await _authorize_and_invoke(
        tool_name="admin_patch_resource",
        parameters={
            "resource_type": resource_type,
            "name": name,
            "patch_json": patch_json,
            "namespace": namespace,
            "cluster_id": cluster_id,
        },
        ctx=ctx,
    )
    logger.info("Exiting admin_patch_resource")
    return result


app = mcp.streamable_http_app()
