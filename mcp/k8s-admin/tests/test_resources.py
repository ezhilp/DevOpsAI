from unittest.mock import Mock

import pytest
from kubernetes.client.exceptions import ApiException

from app import resources


def test_normalize_resource_type_accepts_short_and_natural_aliases():
    assert resources.normalize_resource_type("svc") == "service"
    assert resources.normalize_resource_type("service") == "service"
    assert resources.normalize_resource_type("horizontal pod autoscaler") == "horizontalpodautoscaler"
    assert resources.normalize_resource_type("hpa") == "horizontalpodautoscaler"
    assert resources.normalize_resource_type("replica-set") == "replicaset"


def test_delete_resource_dispatches_to_namespaced_method(monkeypatch):
    fake_api = Mock()
    get_client = Mock(return_value=fake_api)
    monkeypatch.setattr(resources, "get_k8s_client", get_client)

    result = resources.delete_resource(
        resource_type="svc",
        name="api",
        namespace="default",
        cluster_id="local",
    )

    get_client.assert_called_once_with(api_type=resources.CORE_API, cluster_id="local")
    fake_api.delete_namespaced_service.assert_called_once_with(
        name="api",
        namespace="default",
    )
    assert result["success"] is True
    assert result["resource_type"] == "service"


def test_patch_resource_dispatches_to_cluster_scoped_method(monkeypatch):
    fake_api = Mock()
    get_client = Mock(return_value=fake_api)
    patch_json = {"metadata": {"labels": {"env": "dev"}}}
    monkeypatch.setattr(resources, "get_k8s_client", get_client)

    result = resources.patch_resource(
        resource_type="pv",
        name="data-pv",
        patch_json=patch_json,
        cluster_id="local",
    )

    get_client.assert_called_once_with(api_type=resources.CORE_API, cluster_id="local")
    fake_api.patch_persistent_volume.assert_called_once_with(
        name="data-pv",
        body=patch_json,
    )
    assert result["success"] is True
    assert result["resource_type"] == "persistentvolume"


def test_namespaced_resource_requires_namespace():
    with pytest.raises(ValueError, match="namespace is required"):
        resources.delete_resource(resource_type="deployment", name="api")


def test_unsupported_resource_type_is_rejected():
    with pytest.raises(ValueError, match="Unsupported resource_type"):
        resources.patch_resource(
            resource_type="not-real",
            name="api",
            namespace="default",
            patch_json={},
        )


def test_delete_resource_returns_api_error(monkeypatch):
    fake_api = Mock()
    fake_api.delete_namespaced_pod.side_effect = ApiException(
        status=404,
        reason="Not Found",
    )
    monkeypatch.setattr(resources, "get_k8s_client", Mock(return_value=fake_api))

    result = resources.delete_resource(
        resource_type="pod",
        name="missing",
        namespace="default",
    )

    assert result["success"] is False
    assert result["action"] == "delete_resource"
    assert result["status"] == 404
