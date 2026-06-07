import os
from app.logger import get_logger
from typing import Any
from kubernetes import client, config

logger = get_logger(__name__)

KUBE_CONFIG_FILE_PATH = os.getenv("KUBE_CONFIG_FILE_PATH")

# =========================
# API TYPE CONSTANTS
# =========================

CORE_API = "core"
APPS_API = "apps"
BATCH_API = "batch"
NETWORKING_API = "networking"
AUTOSCALING_V1_API = "autoscaling_v1"
AUTOSCALING_V2_API = "autoscaling_v2"
RBAC_API = "rbac"
STORAGE_API = "storage"
POLICY_API = "policy"
CUSTOM_OBJECTS_API = "custom_objects"
COORDINATION_API = "coordination"
ADMISSION_API = "admission"
API_EXTENSIONS_API = "apiextensions"
EVENTS_API = "events"
AUTHENTICATION_API = "authentication"
AUTHORIZATION_API = "authorization"


# =========================
# API MAP
# =========================

API_CLIENT_MAP = {
    CORE_API: client.CoreV1Api,
    APPS_API: client.AppsV1Api,
    BATCH_API: client.BatchV1Api,
    NETWORKING_API: client.NetworkingV1Api,
    AUTOSCALING_V1_API: client.AutoscalingV1Api,
    AUTOSCALING_V2_API: client.AutoscalingV2Api,
    RBAC_API: client.RbacAuthorizationV1Api,
    STORAGE_API: client.StorageV1Api,
    POLICY_API: client.PolicyV1Api,
    CUSTOM_OBJECTS_API: client.CustomObjectsApi,
    COORDINATION_API: client.CoordinationV1Api,
    ADMISSION_API: client.AdmissionregistrationV1Api,
    API_EXTENSIONS_API: client.ApiextensionsV1Api,
    EVENTS_API: client.EventsV1Api,
    AUTHENTICATION_API: client.AuthenticationV1Api,
    AUTHORIZATION_API: client.AuthorizationV1Api,
}


# =========================
# CLIENT FACTORY
# =========================

def get_k8s_client(
    api_type: str = CORE_API,
    cluster_id: str | None = None
) -> Any:

    # if cluster_id:
    #     kubeconfig_path = KUBE_CONFIG_FILE_PATH
    #     context = f"{cluster_id}-context"

    #     api_client = config.new_client_from_config(
    #         config_file=kubeconfig_path,
    #         context=context
    #     )
    # else:
    #     config.load_kube_config()
    #     api_client = client.ApiClient()

    
    config_file_path = None
    context = None

    logger.info(f"KUBE_CONFIG_FILE_PATH: {KUBE_CONFIG_FILE_PATH}, cluster_id: {cluster_id}")
    
    if KUBE_CONFIG_FILE_PATH:
        config_file_path = KUBE_CONFIG_FILE_PATH
    if cluster_id:
        context = f"{cluster_id}-context"

    if config_file_path or context:
        api_client = config.new_client_from_config(
            config_file=config_file_path,
            context=context
        )
    else:
        config.load_kube_config()
        api_client = client.ApiClient()

    api_class = API_CLIENT_MAP.get(api_type)

    if not api_class:
        raise ValueError(
            f"Unsupported api_type '{api_type}'. "
            f"Supported values: {list(API_CLIENT_MAP.keys())}"
        )

    return api_class(api_client)
