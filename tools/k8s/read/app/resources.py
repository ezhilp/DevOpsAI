from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from app.configmap import read_configmap
from app.cronjob import read_cronjob
from app.daemonset import read_daemonset
from app.deployment import read_deployment
from app.endpoints import read_endpoints
from app.hpa import read_hpa
from app.ingress import read_ingress
from app.job import read_job
from app.node import read_node
from app.persistentvolume import read_persistentvolume
from app.persistentvolumeclaim import read_persistentvolumeclaim
from app.pod import read_pod
from app.replicaset import read_replicaset
from app.role import read_role
from app.rolebinding import read_rolebinding
from app.service import read_service
from app.serviceaccount import read_serviceaccount
from app.statefulset import read_statefulset


ReadHandler = Callable[[str, str | None, str | None], dict[str, Any]]


@dataclass(frozen=True)
class ResourceSpec:
    canonical_name: str
    aliases: tuple[str, ...]
    namespaced: bool
    handler: ReadHandler


RESOURCE_SPECS: tuple[ResourceSpec, ...] = (
    ResourceSpec("pod", ("po", "pods"), True, read_pod),
    ResourceSpec("node", ("no", "nodes"), False, read_node),
    ResourceSpec("deployment", ("deploy", "deployments"), True, read_deployment),
    ResourceSpec("replicaset", ("rs", "replicasets", "replica set"), True, read_replicaset),
    ResourceSpec("service", ("svc", "services"), True, read_service),
    ResourceSpec("statefulset", ("sts", "statefulsets"), True, read_statefulset),
    ResourceSpec("daemonset", ("ds", "daemonsets"), True, read_daemonset),
    ResourceSpec("job", ("jobs",), True, read_job),
    ResourceSpec("cronjob", ("cj", "cronjobs"), True, read_cronjob),
    ResourceSpec(
        "horizontalpodautoscaler",
        ("hpa", "horizontal pod autoscaler", "horizontalpodautoscalers"),
        True,
        read_hpa,
    ),
    ResourceSpec("configmap", ("cm", "configmaps"), True, read_configmap),
    ResourceSpec("serviceaccount", ("sa", "service account", "serviceaccounts"), True, read_serviceaccount),
    ResourceSpec("role", ("roles",), True, read_role),
    ResourceSpec("rolebinding", ("rb", "role binding", "rolebindings"), True, read_rolebinding),
    ResourceSpec("ingress", ("ing", "ingresses"), True, read_ingress),
    ResourceSpec("endpoints", ("endpoint", "ep"), True, read_endpoints),
    ResourceSpec("persistentvolume", ("pv", "persistent volume", "persistentvolumes"), False, read_persistentvolume),
    ResourceSpec(
        "persistentvolumeclaim",
        ("pvc", "persistent volume claim", "persistentvolumeclaims"),
        True,
        read_persistentvolumeclaim,
    ),
)


RESOURCE_TYPE_ALIASES = {
    alias: spec.canonical_name
    for spec in RESOURCE_SPECS
    for alias in (spec.canonical_name, *spec.aliases)
}

SUPPORTED_RESOURCE_TYPES = {
    spec.canonical_name: spec.aliases
    for spec in RESOURCE_SPECS
}


def normalize_resource_type(resource_type: str) -> str:
    """Return the canonical read resource type for a user-provided kind or alias."""
    key = resource_type.strip().lower().replace("_", "").replace("-", "").replace(" ", "")
    compact_aliases = {
        alias.replace("_", "").replace("-", "").replace(" ", ""): canonical
        for alias, canonical in RESOURCE_TYPE_ALIASES.items()
    }
    canonical = compact_aliases.get(key)
    if not canonical:
        raise ValueError(
            f"Unsupported resource_type '{resource_type}'. "
            f"Supported values and aliases: {SUPPORTED_RESOURCE_TYPES}"
        )
    return canonical


def get_resource_spec(resource_type: str) -> ResourceSpec:
    """Resolve a supported Kubernetes resource type to its read handler metadata."""
    canonical = normalize_resource_type(resource_type)
    for spec in RESOURCE_SPECS:
        if spec.canonical_name == canonical:
            return spec
    raise ValueError(f"Unsupported resource_type '{resource_type}'")


def list_supported_resource_types() -> dict[str, tuple[str, ...]]:
    """List non-sensitive Kubernetes resource types exposed by this read server."""
    return SUPPORTED_RESOURCE_TYPES


def read_resource(
    resource_type: str,
    name: str,
    namespace: str | None = None,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """Read one supported Kubernetes resource and return a compact diagnostic summary."""
    spec = get_resource_spec(resource_type)
    if spec.namespaced and not namespace:
        raise ValueError(f"namespace is required for resource_type '{spec.canonical_name}'")
    if not spec.namespaced:
        namespace = None
    return spec.handler(name, namespace, cluster_id)
