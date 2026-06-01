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
