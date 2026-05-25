from unittest.mock import Mock

import pytest

from app import connections


def test_get_k8s_client_uses_local_kube_config(monkeypatch):
    fake_api_client = object()
    fake_api = Mock(return_value="core-client")

    load_kube_config = Mock()
    api_client_factory = Mock(return_value=fake_api_client)

    monkeypatch.setattr(connections.config, "load_kube_config", load_kube_config)
    monkeypatch.setattr(connections.client, "ApiClient", api_client_factory)
    monkeypatch.setitem(connections.API_CLIENT_MAP, connections.CORE_API, fake_api)

    result = connections.get_k8s_client()

    load_kube_config.assert_called_once_with()
    api_client_factory.assert_called_once_with()
    fake_api.assert_called_once_with(fake_api_client)
    assert result == "core-client"


def test_get_k8s_client_uses_cluster_context(monkeypatch):
    fake_api_client = object()
    fake_api = Mock(return_value="apps-client")
    new_client_from_config = Mock(return_value=fake_api_client)

    monkeypatch.setattr(
        connections.config,
        "new_client_from_config",
        new_client_from_config,
    )
    monkeypatch.setattr(connections, "KUBE_CONFIG_FILE_PATH", "/custom/kube/config")
    monkeypatch.setitem(connections.API_CLIENT_MAP, connections.APPS_API, fake_api)

    result = connections.get_k8s_client(
        api_type=connections.APPS_API,
        cluster_id="prod",
    )

    new_client_from_config.assert_called_once_with(
        config_file="/custom/kube/config",
        context="prod-context",
    )
    fake_api.assert_called_once_with(fake_api_client)
    assert result == "apps-client"


def test_get_k8s_client_rejects_unsupported_api_type(monkeypatch):
    monkeypatch.setattr(connections.config, "load_kube_config", Mock())
    monkeypatch.setattr(connections.client, "ApiClient", Mock(return_value=object()))

    with pytest.raises(ValueError, match="Unsupported api_type"):
        connections.get_k8s_client(api_type="not-real")
