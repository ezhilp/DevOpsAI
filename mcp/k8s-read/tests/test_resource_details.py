from types import SimpleNamespace
from unittest.mock import Mock

from kubernetes.client.exceptions import ApiException

from app import ingress, node, pod, service


def ns(**kwargs):
    return SimpleNamespace(**kwargs)


def test_get_node_details_returns_capacity_addresses_and_conditions(monkeypatch):
    fake_client = Mock()
    fake_client.read_node.return_value = ns(
        metadata=ns(
            name="worker-1",
            uid="node-uid",
            labels={"role": "worker"},
            annotations={"team": "platform"},
        ),
        status=ns(
            capacity={"cpu": "8", "memory": "32Gi", "pods": "110"},
            allocatable={"cpu": "7500m", "memory": "30Gi", "pods": "100"},
            conditions=[
                ns(
                    type="Ready",
                    status="True",
                    reason="KubeletReady",
                    message="node is ready",
                )
            ],
            addresses=[
                ns(type="InternalIP", address="10.0.0.10"),
                ns(type="Hostname", address="worker-1"),
            ],
            node_info=ns(
                os_image="Ubuntu",
                kernel_version="6.1",
                kubelet_version="v1.29.0",
                container_runtime_version="containerd://1.7",
                architecture="amd64",
                operating_system="linux",
            ),
        ),
    )
    monkeypatch.setattr(node, "get_k8s_client", Mock(return_value=fake_client))

    result = node.get_node_details("worker-1", cluster_id="cluster-a")

    assert result["name"] == "worker-1"
    assert result["uid"] == "node-uid"
    assert result["addresses"]["InternalIP"] == "10.0.0.10"
    assert result["capacity"]["cpu"] == "8"
    assert result["allocatable"]["memory"] == "30Gi"
    assert result["conditions"] == [
        {
            "type": "Ready",
            "status": "True",
            "reason": "KubeletReady",
            "message": "node is ready",
        }
    ]


def test_get_service_details_returns_ports_selector_and_load_balancer(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_service.return_value = ns(
        metadata=ns(
            name="api",
            namespace="default",
            uid="svc-uid",
            labels={"app": "api"},
            annotations={},
        ),
        spec=ns(
            type="LoadBalancer",
            cluster_ip="10.96.0.1",
            external_i_ps=["203.0.113.20"],
            session_affinity="None",
            selector={"app": "api"},
            ports=[
                ns(
                    name="http",
                    protocol="TCP",
                    port=80,
                    target_port=8080,
                    node_port=30080,
                )
            ],
        ),
        status=ns(
            load_balancer=ns(
                ingress=[ns(ip="203.0.113.10", hostname="api.example.com")]
            )
        ),
    )
    get_client = Mock(return_value=fake_client)
    monkeypatch.setattr(service, "get_k8s_client", get_client)

    result = service.get_service_details(
        service_name="api",
        namespace="default",
        cluster_id="cluster-a",
    )

    get_client.assert_called_once_with(api_type=service.CORE_API, cluster_id="cluster-a")
    assert result["success"] is True
    assert result["service"]["type"] == "LoadBalancer"
    assert result["selector"] == {"app": "api"}
    assert result["ports"] == [
        {
            "name": "http",
            "protocol": "TCP",
            "port": 80,
            "target_port": "8080",
            "node_port": 30080,
        }
    ]
    assert result["load_balancer"]["ingress"][0]["hostname"] == "api.example.com"


def test_get_ingress_details_returns_rules_tls_and_load_balancer(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_ingress.return_value = ns(
        metadata=ns(
            name="web",
            namespace="default",
            uid="ing-uid",
            labels={"app": "web"},
            annotations={"k": "v"},
        ),
        spec=ns(
            ingress_class_name="nginx",
            rules=[
                ns(
                    host="web.example.com",
                    http=ns(
                        paths=[
                            ns(
                                path="/",
                                path_type="Prefix",
                                backend=ns(
                                    service=ns(
                                        name="web",
                                        port=ns(name=None, number=80),
                                    )
                                ),
                            )
                        ]
                    ),
                )
            ],
            tls=[ns(hosts=["web.example.com"], secret_name="web-tls")],
        ),
        status=ns(load_balancer=ns(ingress=[ns(ip="198.51.100.5", hostname=None)])),
    )
    monkeypatch.setattr(ingress, "get_k8s_client", Mock(return_value=fake_client))

    result = ingress.get_ingress_details(
        ingress_name="web",
        namespace="default",
        cluster_id="cluster-a",
    )

    assert result["success"] is True
    assert result["ingress"]["ingress_class_name"] == "nginx"
    assert result["rules"] == [
        {
            "host": "web.example.com",
            "paths": [
                {
                    "path": "/",
                    "path_type": "Prefix",
                    "service_name": "web",
                    "service_port_name": None,
                    "service_port_number": 80,
                }
            ],
        }
    ]
    assert result["tls"] == [{"hosts": ["web.example.com"], "secret_name": "web-tls"}]
    assert result["load_balancer"]["ingress"] == [
        {"ip": "198.51.100.5", "hostname": None}
    ]


def test_get_pod_details_returns_container_runtime_and_events(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_pod.return_value = ns(
        metadata=ns(
            name="api-123",
            namespace="default",
            labels={"app": "api"},
            annotations={"owner": "platform"},
        ),
        spec=ns(
            node_name="worker-1",
            restart_policy="Always",
            containers=[
                ns(
                    name="api",
                    image="example/api:1",
                    resources=ns(
                        requests={"cpu": "100m", "memory": "128Mi"},
                        limits={"cpu": "500m", "memory": "512Mi"},
                    ),
                    liveness_probe=None,
                    readiness_probe=None,
                    startup_probe=None,
                )
            ],
        ),
        status=ns(
            phase="Running",
            pod_ip="10.244.0.5",
            container_statuses=[
                ns(
                    name="api",
                    ready=True,
                    restart_count=1,
                    image_id="sha256:abc",
                    state=ns(
                        running=None,
                        waiting=ns(reason="CrashLoopBackOff", message="back-off"),
                        terminated=None,
                    ),
                    last_state=ns(
                        terminated=ns(
                            reason="Error",
                            message="failed",
                            exit_code=1,
                            signal=None,
                            container_id="containerd://abc",
                            started_at="2026-01-01T00:00:00Z",
                            finished_at="2026-01-01T00:00:05Z",
                        )
                    ),
                )
            ],
        ),
    )
    fake_client.list_namespaced_event.return_value = ns(
        items=[
            ns(
                involved_object=ns(kind="Pod", name="api-123"),
                type="Warning",
                reason="BackOff",
                message="Back-off restarting failed container",
                count=3,
                first_timestamp="2026-01-01T00:00:00Z",
                last_timestamp="2026-01-01T00:01:00Z",
            ),
            ns(
                involved_object=ns(kind="Pod", name="other"),
                type="Normal",
                reason="Scheduled",
                message="scheduled",
                count=1,
                first_timestamp="2026-01-01T00:00:00Z",
                last_timestamp="2026-01-01T00:00:00Z",
            ),
        ]
    )
    monkeypatch.setattr(pod, "get_k8s_client", Mock(return_value=fake_client))

    result = pod.get_pod_details(
        namespace="default",
        pod_name="api-123",
        cluster_id="cluster-a",
    )

    assert result["pod"]["name"] == "api-123"
    assert result["pod"]["phase"] == "Running"
    assert result["containers"][0]["resources"]["requests"]["cpu"] == "100m"
    assert result["containers"][0]["runtime_status"]["current_state"] == {
        "type": "waiting",
        "reason": "CrashLoopBackOff",
        "message": "back-off",
    }
    assert result["containers"][0]["runtime_status"]["last_termination"]["exit_code"] == 1
    assert result["events"] == [
        {
            "type": "Warning",
            "reason": "BackOff",
            "message": "Back-off restarting failed container",
            "count": 3,
            "first_timestamp": "2026-01-01T00:00:00Z",
            "last_timestamp": "2026-01-01T00:01:00Z",
        }
    ]


def test_get_pod_deployment_follows_pod_to_replicaset_to_deployment(monkeypatch):
    core_client = Mock()
    apps_client = Mock()
    core_client.read_namespaced_pod.return_value = ns(
        metadata=ns(owner_references=[ns(kind="ReplicaSet", name="api-abc123")])
    )
    apps_client.read_namespaced_replica_set.return_value = ns(
        metadata=ns(owner_references=[ns(kind="Deployment", name="api")])
    )
    get_client = Mock(side_effect=[core_client, apps_client])
    monkeypatch.setattr(pod, "get_k8s_client", get_client)

    result = pod.get_pod_deployment(
        namespace="default",
        pod_name="api-123",
        cluster_id="cluster-a",
    )

    assert result["pod"] == "api-123"
    assert result["replica_set"] == "api-abc123"
    assert result["deployment"] == "api"
    get_client.assert_any_call()
    get_client.assert_any_call(pod.APPS_API)


def test_get_pod_deployment_returns_message_when_pod_has_no_replicaset(monkeypatch):
    core_client = Mock()
    apps_client = Mock()
    core_client.read_namespaced_pod.return_value = ns(
        metadata=ns(owner_references=[ns(kind="Job", name="batch-job")])
    )
    monkeypatch.setattr(
        pod,
        "get_k8s_client",
        Mock(side_effect=[core_client, apps_client]),
    )

    result = pod.get_pod_deployment(namespace="default", pod_name="job-pod")

    assert result == {
        "pod": "job-pod",
        "deployment": None,
        "message": "Pod not owned by ReplicaSet",
    }
    apps_client.read_namespaced_replica_set.assert_not_called()


def test_resource_details_return_error_when_kubernetes_client_raises(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_service.side_effect = ApiException(reason="not found")
    monkeypatch.setattr(service, "get_k8s_client", Mock(return_value=fake_client))

    result = service.get_service_details("missing", "default")

    assert result["success"] is False
    assert result["error"]["type"] == "ApiException"
    assert "not found" in result["error"]["message"]
