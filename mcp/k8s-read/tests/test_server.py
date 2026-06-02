from unittest.mock import Mock

from app import server


def test_server_get_pod_details_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"pod": {"name": "api-123"}})
    log = Mock()
    monkeypatch.setattr(server, "fetch_pod_details", fetcher)
    monkeypatch.setattr(server, "logger", log)

    assert server.get_pod_details(
        cluster_id="cluster-a",
        namespace="default",
        pod_name="api-123",
    ) == {"pod": {"name": "api-123"}}
    fetcher.assert_called_once_with(
        cluster_id="cluster-a",
        namespace="default",
        pod_name="api-123",
    )
    log.info.assert_called_once()


def test_server_get_pod_deployment_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"deployment": "api"})
    monkeypatch.setattr(server, "fetch_pod_deployment", fetcher)

    assert server.get_pod_deployment(
        cluster_id="cluster-a",
        namespace="default",
        pod_name="api-123",
    ) == {"deployment": "api"}
    fetcher.assert_called_once_with(
        cluster_id="cluster-a",
        namespace="default",
        pod_name="api-123",
    )


def test_server_get_node_details_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"name": "worker-1"})
    monkeypatch.setattr(server, "fetch_node_details", fetcher)

    assert server.get_node_details(
        cluster_id="cluster-a",
        node_name="worker-1",
    ) == {"name": "worker-1"}
    fetcher.assert_called_once_with(cluster_id="cluster-a", node_name="worker-1")


def test_server_get_service_details_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"service": {"name": "api"}})
    monkeypatch.setattr(server, "fetch_service_details", fetcher)

    assert server.get_service_details(
        cluster_id="cluster-a",
        namespace="default",
        service_name="api",
    ) == {"service": {"name": "api"}}
    fetcher.assert_called_once_with(
        cluster_id="cluster-a",
        namespace="default",
        service_name="api",
    )


def test_server_get_ingress_details_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"ingress": {"name": "web"}})
    monkeypatch.setattr(server, "fetch_ingress_details", fetcher)

    assert server.get_ingress_details(
        cluster_id="cluster-a",
        namespace="default",
        ingress_name="web",
    ) == {"ingress": {"name": "web"}}
    fetcher.assert_called_once_with(
        cluster_id="cluster-a",
        namespace="default",
        ingress_name="web",
    )


def test_server_get_related_k8s_resources_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"resources": {"pods": []}})
    monkeypatch.setattr(server, "fetch_related_resources", fetcher)

    assert server.get_related_k8s_resources(
        cluster_id="cluster-a",
        namespace="default",
        resource_kind="service",
        name="api",
    ) == {"resources": {"pods": []}}
    fetcher.assert_called_once_with(
        cluster_id="cluster-a",
        resource_kind="service",
        name="api",
        namespace="default",
    )


def test_server_get_related_resource_aliases_delegate_to_generic(monkeypatch):
    generic = Mock(return_value={"ok": True})
    monkeypatch.setattr(server, "get_related_k8s_resources", generic)

    assert server.get_related_resources_for_pod("default", "api-pod", "cluster-a") == {"ok": True}
    assert server.get_related_resources_for_service("default", "api", "cluster-a") == {"ok": True}
    assert server.get_related_resources_for_ingress("default", "api", "cluster-a") == {"ok": True}
    assert server.get_related_resources_for_deployment("default", "api", "cluster-a") == {"ok": True}
    assert server.get_related_resources_for_replicaset("default", "api-abc123", "cluster-a") == {"ok": True}
    assert server.get_related_resources_for_pvc("default", "api-data", "cluster-a") == {"ok": True}
    assert server.get_related_resources_for_pv("pv-api-data", "default", "cluster-a") == {"ok": True}

    assert generic.call_count == 7
    generic.assert_any_call("pod", "api-pod", "default", "cluster-a")
    generic.assert_any_call("service", "api", "default", "cluster-a")
    generic.assert_any_call("ingress", "api", "default", "cluster-a")
    generic.assert_any_call("deployment", "api", "default", "cluster-a")
    generic.assert_any_call("replicaset", "api-abc123", "default", "cluster-a")
    generic.assert_any_call("pvc", "api-data", "default", "cluster-a")
    generic.assert_any_call("pv", "pv-api-data", "default", "cluster-a")
