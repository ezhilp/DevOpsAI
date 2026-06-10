from unittest.mock import Mock

from app import server


def test_server_get_resource_details_delegates_to_dispatcher(monkeypatch):
    fetcher = Mock(return_value={"success": True, "resource_type": "pod"})
    log = Mock()
    monkeypatch.setattr(server, "fetch_resource", fetcher)
    monkeypatch.setattr(server, "logger", log)

    assert server.read_get_resource_details(
        resource_type="pod",
        name="api-123",
        namespace="default",
        cluster_id="cluster-a",
    ) == {"success": True, "resource_type": "pod"}

    fetcher.assert_called_once_with(
        resource_type="pod",
        name="api-123",
        namespace="default",
        cluster_id="cluster-a",
    )
    log.info.assert_called_once()


def test_server_list_supported_resource_types_delegates(monkeypatch):
    fetcher = Mock(return_value={"pod": ("po", "pods")})
    monkeypatch.setattr(server, "fetch_supported_resource_types", fetcher)

    assert server.read_list_supported_resource_types() == {"pod": ("po", "pods")}
    fetcher.assert_called_once_with()
