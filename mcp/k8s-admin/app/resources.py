from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from kubernetes.client.exceptions import ApiException

from app.connections import (
    APPS_API,
    AUTOSCALING_V2_API,
    BATCH_API,
    CORE_API,
    NETWORKING_API,
    RBAC_API,
    get_k8s_client,
)
from app.logger import get_logger


logger = get_logger(__name__)


@dataclass(frozen=True)
class ResourceSpec:
    canonical_name: str
    aliases: tuple[str, ...]
    api_type: str
    namespaced: bool
    delete_method: str
    patch_method: str


RESOURCE_SPECS: tuple[ResourceSpec, ...] = (
    ResourceSpec("pod", ("po", "pods"), CORE_API, True, "delete_namespaced_pod", "patch_namespaced_pod"),
    ResourceSpec("deployment", ("deploy", "deployments"), APPS_API, True, "delete_namespaced_deployment", "patch_namespaced_deployment"),
    ResourceSpec("replicaset", ("rs", "replicasets", "replica set"), APPS_API, True, "delete_namespaced_replica_set", "patch_namespaced_replica_set"),
    ResourceSpec("service", ("svc", "services"), CORE_API, True, "delete_namespaced_service", "patch_namespaced_service"),
    ResourceSpec("ingress", ("ing", "ingresses"), NETWORKING_API, True, "delete_namespaced_ingress", "patch_namespaced_ingress"),
    ResourceSpec("persistentvolume", ("pv", "persistent volume", "persistentvolumes"), CORE_API, False, "delete_persistent_volume", "patch_persistent_volume"),
    ResourceSpec("persistentvolumeclaim", ("pvc", "persistent volume claim", "persistentvolumeclaims"), CORE_API, True, "delete_namespaced_persistent_volume_claim", "patch_namespaced_persistent_volume_claim"),
    ResourceSpec("statefulset", ("sts", "statefulsets"), APPS_API, True, "delete_namespaced_stateful_set", "patch_namespaced_stateful_set"),
    ResourceSpec("daemonset", ("ds", "daemonsets"), APPS_API, True, "delete_namespaced_daemon_set", "patch_namespaced_daemon_set"),
    ResourceSpec("job", ("jobs",), BATCH_API, True, "delete_namespaced_job", "patch_namespaced_job"),
    ResourceSpec("cronjob", ("cj", "cronjobs"), BATCH_API, True, "delete_namespaced_cron_job", "patch_namespaced_cron_job"),
    ResourceSpec("configmap", ("cm", "configmaps"), CORE_API, True, "delete_namespaced_config_map", "patch_namespaced_config_map"),
    ResourceSpec("secret", ("secrets",), CORE_API, True, "delete_namespaced_secret", "patch_namespaced_secret"),
    ResourceSpec("serviceaccount", ("sa", "service account", "serviceaccounts"), CORE_API, True, "delete_namespaced_service_account", "patch_namespaced_service_account"),
    ResourceSpec("role", ("roles",), RBAC_API, True, "delete_namespaced_role", "patch_namespaced_role"),
    ResourceSpec("rolebinding", ("rb", "role binding", "rolebindings"), RBAC_API, True, "delete_namespaced_role_binding", "patch_namespaced_role_binding"),
    ResourceSpec("horizontalpodautoscaler", ("hpa", "horizontal pod autoscaler", "horizontalpodautoscalers"), AUTOSCALING_V2_API, True, "delete_namespaced_horizontal_pod_autoscaler", "patch_namespaced_horizontal_pod_autoscaler"),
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
    canonical = normalize_resource_type(resource_type)
    for spec in RESOURCE_SPECS:
        if spec.canonical_name == canonical:
            return spec
    raise ValueError(f"Unsupported resource_type '{resource_type}'")


def _api_error(action: str, spec: ResourceSpec, name: str, namespace: str | None, exc: ApiException) -> dict[str, Any]:
    logger.exception(
        "Kubernetes API error during %s: resource='%s' namespace='%s' name='%s' status='%s'",
        action,
        spec.canonical_name,
        namespace,
        name,
        getattr(exc, "status", None),
    )
    return {
        "success": False,
        "action": action,
        "resource_type": spec.canonical_name,
        "name": name,
        "namespace": namespace,
        "status": getattr(exc, "status", None),
        "reason": getattr(exc, "reason", None),
        "message": getattr(exc, "body", None) or str(exc),
    }


def _validate_namespace(spec: ResourceSpec, namespace: str | None) -> None:
    if spec.namespaced and not namespace:
        raise ValueError(f"namespace is required for resource_type '{spec.canonical_name}'")


def _call_resource_method(
    *,
    action: str,
    resource_type: str,
    name: str,
    namespace: str | None,
    cluster_id: str | None,
    patch_json: dict[str, Any] | None = None,
) -> dict[str, Any]:
    spec = get_resource_spec(resource_type)
    _validate_namespace(spec, namespace)

    api = get_k8s_client(api_type=spec.api_type, cluster_id=cluster_id)
    method_name = spec.delete_method if action == "delete_resource" else spec.patch_method
    method: Callable[..., Any] = getattr(api, method_name)

    kwargs: dict[str, Any] = {"name": name}
    if spec.namespaced:
        kwargs["namespace"] = namespace
    if patch_json is not None:
        kwargs["body"] = patch_json

    logger.info(
        "Calling Kubernetes admin method: action='%s' resource='%s' method='%s' namespace='%s' name='%s' cluster='%s'",
        action,
        spec.canonical_name,
        method_name,
        namespace,
        name,
        cluster_id,
    )

    try:
        method(**kwargs)
    except ApiException as exc:
        return _api_error(action, spec, name, namespace, exc)

    return {
        "success": True,
        "action": action,
        "resource_type": spec.canonical_name,
        "name": name,
        "namespace": namespace,
        "cluster_id": cluster_id,
    }


def delete_pod(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="pod", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_deployment(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="deployment", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_replicaset(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="replicaset", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_service(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="service", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_ingress(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="ingress", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_persistentvolume(name: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="persistentvolume", name=name, namespace=None, cluster_id=cluster_id)


def delete_persistentvolumeclaim(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="persistentvolumeclaim", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_statefulset(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="statefulset", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_daemonset(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="daemonset", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_job(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="job", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_cronjob(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="cronjob", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_configmap(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="configmap", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_secret(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="secret", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_serviceaccount(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="serviceaccount", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_role(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="role", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_rolebinding(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="rolebinding", name=name, namespace=namespace, cluster_id=cluster_id)


def delete_horizontalpodautoscaler(name: str, namespace: str, cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="delete_resource", resource_type="horizontalpodautoscaler", name=name, namespace=namespace, cluster_id=cluster_id)


DELETE_RESOURCE_HANDLERS = {
    spec.canonical_name: globals()[f"delete_{spec.canonical_name}"]
    for spec in RESOURCE_SPECS
}


def patch_pod(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="pod", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_deployment(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="deployment", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_replicaset(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="replicaset", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_service(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="service", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_ingress(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="ingress", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_persistentvolume(name: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="persistentvolume", name=name, namespace=None, cluster_id=cluster_id, patch_json=patch_json)


def patch_persistentvolumeclaim(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="persistentvolumeclaim", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_statefulset(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="statefulset", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_daemonset(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="daemonset", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_job(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="job", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_cronjob(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="cronjob", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_configmap(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="configmap", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_secret(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="secret", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_serviceaccount(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="serviceaccount", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_role(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="role", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_rolebinding(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="rolebinding", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


def patch_horizontalpodautoscaler(name: str, namespace: str, patch_json: dict[str, Any], cluster_id: str | None = None) -> dict[str, Any]:
    return _call_resource_method(action="patch_resource", resource_type="horizontalpodautoscaler", name=name, namespace=namespace, cluster_id=cluster_id, patch_json=patch_json)


PATCH_RESOURCE_HANDLERS = {
    spec.canonical_name: globals()[f"patch_{spec.canonical_name}"]
    for spec in RESOURCE_SPECS
}


def delete_resource(
    resource_type: str,
    name: str,
    namespace: str | None = None,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    spec = get_resource_spec(resource_type)
    handler = DELETE_RESOURCE_HANDLERS[spec.canonical_name]
    if spec.namespaced:
        return handler(name=name, namespace=namespace, cluster_id=cluster_id)
    return handler(name=name, cluster_id=cluster_id)


def patch_resource(
    resource_type: str,
    name: str,
    patch_json: dict[str, Any],
    namespace: str | None = None,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    spec = get_resource_spec(resource_type)
    handler = PATCH_RESOURCE_HANDLERS[spec.canonical_name]
    if spec.namespaced:
        return handler(name=name, namespace=namespace, patch_json=patch_json, cluster_id=cluster_id)
    return handler(name=name, patch_json=patch_json, cluster_id=cluster_id)
