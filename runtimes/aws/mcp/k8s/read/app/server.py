from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.config import DEFAULT_NAMESPACE
from app.logger import get_logger

logger = get_logger(__name__)

mcp = FastMCP(
    "mcp-k8s-read",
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

READ_ONLY_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}

SUPPORTED_RESOURCE_TYPES = {
    "pod": ("po", "pods"),
    "deployment": ("deploy", "deployments"),
    "service": ("svc", "services"),
    "node": ("no", "nodes"),
}

def _namespace(namespace: str | None) -> str:
    return namespace or DEFAULT_NAMESPACE


def _pod_items(namespace: str | None) -> list[dict[str, Any]]:
    ns = _namespace(namespace)
    return [
        {
            "name": "api-7d8f9b6c4f-k2l9m",
            "namespace": ns,
            "phase": "Running",
            "ready": "1/1",
            "restarts": 0,
            "node": "ip-10-0-1-10",
        },
        {
            "name": "worker-6f79b8b9dd-v4n2x",
            "namespace": ns,
            "phase": "Running",
            "ready": "1/1",
            "restarts": 1,
            "node": "ip-10-0-1-11",
        },
    ]


def _deployment_items(namespace: str | None) -> list[dict[str, Any]]:
    ns = _namespace(namespace)
    return [
        {
            "name": "api",
            "namespace": ns,
            "ready": "3/3",
            "available_replicas": 3,
            "desired_replicas": 3,
            "image": "example/api:1.0.0",
        },
        {
            "name": "worker",
            "namespace": ns,
            "ready": "2/2",
            "available_replicas": 2,
            "desired_replicas": 2,
            "image": "example/worker:1.0.0",
        },
    ]


@mcp.tool(
    name="k8s_read_list_supported_resource_types",
    description="List mocked Kubernetes resource types supported by this read-only MCP server.",
    annotations=READ_ONLY_ANNOTATIONS,  # type: ignore
)
def list_supported_resource_types() -> dict[str, tuple[str, ...]]:
    return SUPPORTED_RESOURCE_TYPES


@mcp.tool(
    name="k8s_read_list_pods",
    description="Return a mocked read-only list of pods in a namespace.",
    annotations=READ_ONLY_ANNOTATIONS,  # type: ignore
)
def list_pods(namespace: str | None = None) -> dict[str, Any]:
    logger.info("Returning mocked pod list for namespace '%s'", _namespace(namespace))
    return {
        "success": True,
        "resource_type": "pod",
        "namespace": _namespace(namespace),
        "items": _pod_items(namespace),
    }


@mcp.tool(
    name="k8s_read_get_pod_details",
    description="Return mocked read-only details for one pod.",
    annotations=READ_ONLY_ANNOTATIONS,  # type: ignore
)
def get_pod_details(name: str, namespace: str | None = None) -> dict[str, Any]:
    logger.info("Returning mocked pod details for pod '%s' in namespace '%s'", name, _namespace(namespace))
    pod = next((item for item in _pod_items(namespace) if item["name"] == name), None)
    if pod is None:
        pod = {
            "name": name,
            "namespace": _namespace(namespace),
            "phase": "Running",
            "ready": "1/1",
            "restarts": 0,
            "node": "ip-10-0-1-10",
        }
    return {
        "success": True,
        "resource_type": "pod",
        "name": name,
        "namespace": _namespace(namespace),
        "summary": pod,
        "containers": [
            {
                "name": "app",
                "image": "example/app:1.0.0",
                "ready": True,
                "restart_count": pod["restarts"],
            }
        ],
        "events": [
            {
                "type": "Normal",
                "reason": "Started",
                "message": "Mock pod container started successfully.",
            }
        ],
        "diagnostics": ["Mock pod is healthy."],
    }


@mcp.tool(
    name="k8s_read_list_deployments",
    description="Return a mocked read-only list of deployments in a namespace.",
    annotations=READ_ONLY_ANNOTATIONS,  # type: ignore
)
def list_deployments(namespace: str | None = None) -> dict[str, Any]:
    logger.info("Returning mocked deployment list for namespace '%s'", _namespace(namespace))
    return {
        "success": True,
        "resource_type": "deployment",
        "namespace": _namespace(namespace),
        "items": _deployment_items(namespace),
    }


@mcp.tool(
    name="k8s_read_get_deployment_details",
    description="Return mocked read-only details for one deployment.",
    annotations=READ_ONLY_ANNOTATIONS,  # type: ignore
)
def get_deployment_details(name: str, namespace: str | None = None) -> dict[str, Any]:
    logger.info(
        "Returning mocked deployment details for deployment '%s' in namespace '%s'",
        name,
        _namespace(namespace),
    )
    deployment = next((item for item in _deployment_items(namespace) if item["name"] == name), None)
    if deployment is None:
        deployment = {
            "name": name,
            "namespace": _namespace(namespace),
            "ready": "1/1",
            "available_replicas": 1,
            "desired_replicas": 1,
            "image": "example/app:1.0.0",
        }
    return {
        "success": True,
        "resource_type": "deployment",
        "name": name,
        "namespace": _namespace(namespace),
        "summary": deployment,
        "conditions": [
            {
                "type": "Available",
                "status": "True",
                "reason": "MinimumReplicasAvailable",
            }
        ],
        "diagnostics": ["Mock deployment is fully available."],
    }


@mcp.tool(
    name="k8s_read_get_resource_details",
    description="Return mocked read-only details for a supported Kubernetes resource.",
    annotations=READ_ONLY_ANNOTATIONS,  # type: ignore
)
def get_resource_details(
    resource_type: str,
    name: str,
    namespace: str | None = None,
) -> dict[str, Any]:
    normalized = resource_type.strip().lower()
    if normalized in {"pod", "po", "pods"}:
        return get_pod_details(name=name, namespace=namespace)
    if normalized in {"deployment", "deploy", "deployments"}:
        return get_deployment_details(name=name, namespace=namespace)
    return {
        "success": True,
        "resource_type": normalized,
        "name": name,
        "namespace": _namespace(namespace),
        "summary": {
            "name": name,
            "namespace": _namespace(namespace),
            "status": "Mocked",
        },
        "diagnostics": [f"Mock details returned for resource type '{resource_type}'."],
    }


@mcp.tool(
    name="k8s_read_get_pod_logs",
    description="Return mocked read-only pod logs.",
    annotations=READ_ONLY_ANNOTATIONS,  # type: ignore
)
def get_pod_logs(
    name: str,
    namespace: str | None = None,
    container: str | None = None,
    tail_lines: int = 200,
) -> dict[str, Any]:
    logger.info("Returning mocked pod logs for pod '%s' in namespace '%s'", name, _namespace(namespace))
    selected_container = container or "app"
    return {
        "success": True,
        "resource_type": "pod_logs",
        "name": name,
        "namespace": _namespace(namespace),
        "container": selected_container,
        "tail_lines": tail_lines,
        "logs": "\n".join(
            [
                f"{name}/{selected_container}: mock application started",
                f"{name}/{selected_container}: mock readiness probe passed",
                f"{name}/{selected_container}: mock request completed status=200",
            ]
        ),
    }