from unittest.mock import Mock

from app import server


def test_server_scale_deployment_delegates_to_action(monkeypatch):
    action = Mock(return_value={"success": True})
    monkeypatch.setattr(server, "update_deployment_scale", action)

    assert server.action_scale_deployment(
        namespace="default",
        deployment_name="api",
        replica_count=3,
        cluster_id="local",
    ) == {"success": True}
    action.assert_called_once_with(
        cluster_id="local",
        namespace="default",
        deployment_name="api",
        replica_count=3,
    )


def test_server_rollout_restart_delegates_to_action(monkeypatch):
    action = Mock(return_value={"success": True})
    monkeypatch.setattr(server, "restart_deployment", action)

    assert server.action_rollout_restart(
        namespace="default",
        deployment_name="api",
        cluster_id="local",
    ) == {"success": True}
    action.assert_called_once_with(
        cluster_id="local",
        namespace="default",
        deployment_name="api",
    )
