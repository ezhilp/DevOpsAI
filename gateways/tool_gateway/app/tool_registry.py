from __future__ import annotations

from dataclasses import dataclass

from app.config import (
    MCP_K8S_ACTION_TOOL_NAME_PREFIX,
    MCP_K8S_ACTION_URL,
    MCP_K8S_ADMIN_TOOL_NAME_PREFIX,
    MCP_K8S_ADMIN_URL,
    MCP_K8S_READ_TOOL_NAME_PREFIX,
    MCP_K8S_READ_URL,
)
from app.logger import get_logger


logger = get_logger(__name__)


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    service_name: str
    base_url: str
    name_prefix: str
    action: str
    destructive: bool


def get_tool_registry() -> dict[str, ToolDefinition]:
    logger.info("Entering get_tool_registry")
    registry = {
        "read_get_resource_details": ToolDefinition(
            name="read_get_resource_details",
            service_name="k8s-read",
            base_url=MCP_K8S_READ_URL,
            name_prefix=MCP_K8S_READ_TOOL_NAME_PREFIX,
            action="read",
            destructive=False,
        ),
        "read_list_supported_resource_types": ToolDefinition(
            name="read_list_supported_resource_types",
            service_name="k8s-read",
            base_url=MCP_K8S_READ_URL,
            name_prefix=MCP_K8S_READ_TOOL_NAME_PREFIX,
            action="read",
            destructive=False,
        ),
        "action_scale_deployment": ToolDefinition(
            name="action_scale_deployment",
            service_name="k8s-action",
            base_url=MCP_K8S_ACTION_URL,
            name_prefix=MCP_K8S_ACTION_TOOL_NAME_PREFIX,
            action="update",
            destructive=True,
        ),
        "action_rollout_restart": ToolDefinition(
            name="action_rollout_restart",
            service_name="k8s-action",
            base_url=MCP_K8S_ACTION_URL,
            name_prefix=MCP_K8S_ACTION_TOOL_NAME_PREFIX,
            action="restart",
            destructive=True,
        ),
        "admin_delete_resource": ToolDefinition(
            name="admin_delete_resource",
            service_name="k8s-admin",
            base_url=MCP_K8S_ADMIN_URL,
            name_prefix=MCP_K8S_ADMIN_TOOL_NAME_PREFIX,
            action="delete",
            destructive=True,
        ),
        "admin_patch_resource": ToolDefinition(
            name="admin_patch_resource",
            service_name="k8s-admin",
            base_url=MCP_K8S_ADMIN_URL,
            name_prefix=MCP_K8S_ADMIN_TOOL_NAME_PREFIX,
            action="patch",
            destructive=True,
        ),
    }
    logger.info("Exiting get_tool_registry")
    return registry
