from unittest.mock import Mock

from app import server
from app.requests import (
    get_ingress_request,
    get_node_request,
    get_pod_request,
    get_service_request,
)


def test_server_get_pod_details_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"pod": {"name": "api-123"}})
    log = Mock()
    monkeypatch.setattr(server, "fetch_pod_details", fetcher)
    monkeypatch.setattr(server, "logger", log)

    request = get_pod_request(
        cluster_id="cluster-a",
        namespace="default",
        pod_name="api-123",
    )

    assert server.get_pod_details(request) == {"pod": {"name": "api-123"}}
    fetcher.assert_called_once_with(
        cluster_id="cluster-a",
        namespace="default",
        pod_name="api-123",
    )
    log.info.assert_called_once()


def test_server_get_pod_deployment_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"deployment": "api"})
    monkeypatch.setattr(server, "fetch_pod_deployment", fetcher)

    request = get_pod_request(
        cluster_id="cluster-a",
        namespace="default",
        pod_name="api-123",
    )

    assert server.get_pod_deployment(request) == {"deployment": "api"}
    fetcher.assert_called_once_with(
        cluster_id="cluster-a",
        namespace="default",
        pod_name="api-123",
    )


def test_server_get_node_details_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"name": "worker-1"})
    monkeypatch.setattr(server, "fetch_node_details", fetcher)

    request = get_node_request(cluster_id="cluster-a", node_name="worker-1")

    assert server.get_node_details(request) == {"name": "worker-1"}
    fetcher.assert_called_once_with(cluster_id="cluster-a", node_name="worker-1")


def test_server_get_service_details_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"service": {"name": "api"}})
    monkeypatch.setattr(server, "fetch_service_details", fetcher)

    request = get_service_request(
        cluster_id="cluster-a",
        namespace="default",
        service_name="api",
    )

    assert server.get_service_details(request) == {"service": {"name": "api"}}
    fetcher.assert_called_once_with(
        cluster_id="cluster-a",
        namespace="default",
        service_name="api",
    )


def test_server_get_ingress_details_delegates_to_fetcher(monkeypatch):
    fetcher = Mock(return_value={"ingress": {"name": "web"}})
    monkeypatch.setattr(server, "fetch_ingress_details", fetcher)

    request = get_ingress_request(
        cluster_id="cluster-a",
        namespace="default",
        ingress_name="web",
    )

    assert server.get_ingress_details(request) == {"ingress": {"name": "web"}}
    fetcher.assert_called_once_with(
        cluster_id="cluster-a",
        namespace="default",
        ingress_name="web",
    )
