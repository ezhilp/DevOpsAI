from unittest.mock import Mock

from app import server


def test_server_delete_resource_delegates_to_admin(monkeypatch):
    admin = Mock(return_value={"success": True})
    monkeypatch.setattr(server, "delete_k8s_resource", admin)

    assert server.admin_delete_resource(
        resource_type="svc",
        name="api",
        namespace="default",
        cluster_id="local",
    ) == {"success": True}
    admin.assert_called_once_with(
        resource_type="svc",
        name="api",
        namespace="default",
        cluster_id="local",
    )


def test_server_patch_resource_delegates_to_admin(monkeypatch):
    admin = Mock(return_value={"success": True})
    patch_json = {"metadata": {"labels": {"team": "platform"}}}
    monkeypatch.setattr(server, "patch_k8s_resource", admin)

    assert server.admin_patch_resource(
        resource_type="hpa",
        name="api",
        namespace="default",
        cluster_id="local",
        patch_json=patch_json,
    ) == {"success": True}
    admin.assert_called_once_with(
        resource_type="hpa",
        name="api",
        namespace="default",
        cluster_id="local",
        patch_json=patch_json,
    )


def test_list_supported_resource_types_exposes_aliases():
    supported = server.admin_list_supported_resource_types()

    assert "service" in supported
    assert "svc" in supported["service"]
    assert "horizontalpodautoscaler" in supported
    assert "hpa" in supported["horizontalpodautoscaler"]
