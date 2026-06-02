from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from kubernetes.client.exceptions import ApiException

from app.connections import APPS_API, get_k8s_client
from app.logger import get_logger


RESTART_ANNOTATION = "kubectl.kubernetes.io/restartedAt"

logger = get_logger(__name__)


def _api_error(action: str, namespace: str, deployment_name: str, exc: ApiException) -> dict[str, Any]:
    logger.exception(
        "Kubernetes API error during %s: namespace='%s' deployment='%s' status='%s'",
        action,
        namespace,
        deployment_name,
        getattr(exc, "status", None),
    )
    return {
        "success": False,
        "action": action,
        "namespace": namespace,
        "deployment_name": deployment_name,
        "status": getattr(exc, "status", None),
        "reason": getattr(exc, "reason", None),
        "message": getattr(exc, "body", None) or str(exc),
    }


def scale_deployment(
    namespace: str,
    deployment_name: str,
    replica_count: int,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    if replica_count < 0:
        raise ValueError("replica_count must be greater than or equal to 0")

    apps = get_k8s_client(api_type=APPS_API, cluster_id=cluster_id)
    body = {
        "spec": {
            "replicas": replica_count,
        },
    }

    logger.info(
        "Scaling deployment: namespace='%s' deployment='%s' replicas='%s' cluster='%s'",
        namespace,
        deployment_name,
        replica_count,
        cluster_id,
    )

    try:
        response = apps.patch_namespaced_deployment_scale(
            name=deployment_name,
            namespace=namespace,
            body=body,
        )
    except ApiException as exc:
        return _api_error("scale_deployment", namespace, deployment_name, exc)

    observed_replicas = getattr(getattr(response, "spec", None), "replicas", replica_count)
    return {
        "success": True,
        "action": "scale_deployment",
        "namespace": namespace,
        "deployment_name": deployment_name,
        "cluster_id": cluster_id,
        "replica_count": observed_replicas,
        "requested_replica_count": replica_count,
    }


def rollout_restart(
    namespace: str,
    deployment_name: str,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    apps = get_k8s_client(api_type=APPS_API, cluster_id=cluster_id)
    restarted_at = datetime.now(timezone.utc).isoformat()
    body = {
        "spec": {
            "template": {
                "metadata": {
                    "annotations": {
                        RESTART_ANNOTATION: restarted_at,
                    },
                },
            },
        },
    }

    logger.info(
        "Restarting deployment rollout: namespace='%s' deployment='%s' cluster='%s'",
        namespace,
        deployment_name,
        cluster_id,
    )

    try:
        apps.patch_namespaced_deployment(
            name=deployment_name,
            namespace=namespace,
            body=body,
        )
    except ApiException as exc:
        return _api_error("rollout_restart", namespace, deployment_name, exc)

    return {
        "success": True,
        "action": "rollout_restart",
        "namespace": namespace,
        "deployment_name": deployment_name,
        "cluster_id": cluster_id,
        "restarted_at": restarted_at,
        "annotation": RESTART_ANNOTATION,
    }
