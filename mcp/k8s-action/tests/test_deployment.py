from types import SimpleNamespace as ns
from unittest.mock import Mock

import pytest
from kubernetes.client.exceptions import ApiException

from app import deployment


def test_scale_deployment_patches_scale(monkeypatch):
    fake_apps = Mock()
    fake_apps.patch_namespaced_deployment_scale.return_value = ns(spec=ns(replicas=4))
    get_client = Mock(return_value=fake_apps)

    monkeypatch.setattr(deployment, "get_k8s_client", get_client)

    result = deployment.scale_deployment(
        cluster_id="local",
        namespace="default",
        deployment_name="api",
        replica_count=4,
    )

    get_client.assert_called_once_with(api_type=deployment.APPS_API, cluster_id="local")
    fake_apps.patch_namespaced_deployment_scale.assert_called_once_with(
        name="api",
        namespace="default",
        body={"spec": {"replicas": 4}},
    )
    assert result["success"] is True
    assert result["replica_count"] == 4


def test_scale_deployment_rejects_negative_replica_count():
    with pytest.raises(ValueError, match="replica_count"):
        deployment.scale_deployment(
            namespace="default",
            deployment_name="api",
            replica_count=-1,
        )


def test_rollout_restart_patches_restart_annotation(monkeypatch):
    fake_apps = Mock()
    get_client = Mock(return_value=fake_apps)

    monkeypatch.setattr(deployment, "get_k8s_client", get_client)

    result = deployment.rollout_restart(
        cluster_id="local",
        namespace="default",
        deployment_name="api",
    )

    get_client.assert_called_once_with(api_type=deployment.APPS_API, cluster_id="local")
    fake_apps.patch_namespaced_deployment.assert_called_once()

    call = fake_apps.patch_namespaced_deployment.call_args.kwargs
    assert call["name"] == "api"
    assert call["namespace"] == "default"
    annotations = call["body"]["spec"]["template"]["metadata"]["annotations"]
    assert deployment.RESTART_ANNOTATION in annotations
    assert result["success"] is True
    assert result["annotation"] == deployment.RESTART_ANNOTATION


def test_rollout_restart_returns_api_error(monkeypatch):
    fake_apps = Mock()
    fake_apps.patch_namespaced_deployment.side_effect = ApiException(
        status=404,
        reason="Not Found",
    )
    monkeypatch.setattr(deployment, "get_k8s_client", Mock(return_value=fake_apps))

    result = deployment.rollout_restart(
        namespace="default",
        deployment_name="missing",
    )

    assert result["success"] is False
    assert result["action"] == "rollout_restart"
    assert result["status"] == 404
