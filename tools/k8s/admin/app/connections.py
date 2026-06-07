import os
from typing import Any

from kubernetes import client, config

from app.logger import get_logger


logger = get_logger(__name__)

KUBE_CONFIG_FILE_PATH = os.getenv("KUBE_CONFIG_FILE_PATH")

CORE_API = "core"
APPS_API = "apps"
BATCH_API = "batch"
NETWORKING_API = "networking"
RBAC_API = "rbac"
AUTOSCALING_V2_API = "autoscaling_v2"

API_CLIENT_MAP = {
    CORE_API: client.CoreV1Api,
    APPS_API: client.AppsV1Api,
    BATCH_API: client.BatchV1Api,
    NETWORKING_API: client.NetworkingV1Api,
    RBAC_API: client.RbacAuthorizationV1Api,
    AUTOSCALING_V2_API: client.AutoscalingV2Api,
}


def get_k8s_client(
    api_type: str = CORE_API,
    cluster_id: str | None = None,
) -> Any:
    config_file_path = KUBE_CONFIG_FILE_PATH
    context = f"{cluster_id}-context" if cluster_id else None

    logger.info(
        "Creating Kubernetes client: api_type='%s' kube_config='%s' cluster_id='%s'",
        api_type,
        config_file_path,
        cluster_id,
    )

    api_client = config.new_client_from_config(
        config_file=config_file_path,
        context=context,
    )

    api_class = API_CLIENT_MAP.get(api_type)
    if not api_class:
        raise ValueError(
            f"Unsupported api_type '{api_type}'. "
            f"Supported values: {list(API_CLIENT_MAP.keys())}"
        )

    return api_class(api_client)
