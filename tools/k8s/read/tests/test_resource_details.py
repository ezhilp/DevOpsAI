from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from kubernetes.client.exceptions import ApiException

from app import (
    configmap,
    cronjob,
    daemonset,
    deployment,
    endpoints,
    hpa,
    ingress,
    job,
    node,
    persistentvolume,
    persistentvolumeclaim,
    pod,
    replicaset,
    resources,
    role,
    rolebinding,
    service,
    serviceaccount,
    statefulset,
)


def ns(**kwargs):
    return SimpleNamespace(**kwargs)


def metadata(name="api", namespace="default", labels=None, annotations=None, owners=None):
    return ns(
        name=name,
        namespace=namespace,
        labels=labels or {},
        annotations=annotations or {},
        owner_references=owners or [],
    )


def test_resource_dispatcher_normalizes_aliases_and_blocks_sensitive_resources():
    assert resources.normalize_resource_type("svc") == "service"
    assert resources.normalize_resource_type("STS") == "statefulset"
    assert resources.normalize_resource_type("horizontal pod autoscaler") == "horizontalpodautoscaler"
    assert resources.normalize_resource_type("endpoint") == "endpoints"
    assert resources.normalize_resource_type("pv") == "persistentvolume"
    assert resources.normalize_resource_type("pvc") == "persistentvolumeclaim"
    assert resources.normalize_resource_type("cm") == "configmap"
    assert resources.normalize_resource_type("nodes") == "node"
    assert resources.normalize_resource_type("rs") == "replicaset"
    assert resources.normalize_resource_type("ds") == "daemonset"
    assert resources.normalize_resource_type("jobs") == "job"
    assert resources.normalize_resource_type("cj") == "cronjob"
    assert resources.normalize_resource_type("service account") == "serviceaccount"
    assert resources.normalize_resource_type("roles") == "role"
    assert resources.normalize_resource_type("role binding") == "rolebinding"

    assert "secret" not in resources.list_supported_resource_types()
    with pytest.raises(ValueError, match="Unsupported resource_type 'secret'"):
        resources.normalize_resource_type("secret")


def test_resource_dispatcher_requires_namespace_for_namespaced_resources(monkeypatch):
    handler = Mock(return_value={"success": True})
    monkeypatch.setitem(resources.RESOURCE_TYPE_ALIASES, "fakepod", "pod")
    monkeypatch.setattr(resources, "RESOURCE_SPECS", (resources.ResourceSpec("pod", (), True, handler),))

    with pytest.raises(ValueError, match="namespace is required"):
        resources.read_resource("fakepod", "api")


def test_resource_dispatcher_omits_namespace_for_persistent_volume(monkeypatch):
    handler = Mock(return_value={"success": True})
    monkeypatch.setitem(resources.RESOURCE_TYPE_ALIASES, "pvtest", "persistentvolume")
    monkeypatch.setattr(
        resources,
        "RESOURCE_SPECS",
        (resources.ResourceSpec("persistentvolume", (), False, handler),),
    )

    assert resources.read_resource("pvtest", "pv-api", namespace="ignored") == {"success": True}
    handler.assert_called_once_with("pv-api", None, None)


def test_resource_dispatcher_omits_namespace_for_node(monkeypatch):
    handler = Mock(return_value={"success": True})
    monkeypatch.setitem(resources.RESOURCE_TYPE_ALIASES, "nodetest", "node")
    monkeypatch.setattr(
        resources,
        "RESOURCE_SPECS",
        (resources.ResourceSpec("node", (), False, handler),),
    )

    assert resources.read_resource("nodetest", "worker-1", namespace="ignored") == {"success": True}
    handler.assert_called_once_with("worker-1", None, None)


def test_read_node_summarizes_capacity_conditions_taints_and_runtime(monkeypatch):
    fake_client = Mock()
    fake_client.read_node.return_value = ns(
        metadata=metadata(name="worker-1", namespace=None, labels={"node-role.kubernetes.io/worker": "true"}),
        spec=ns(
            unschedulable=True,
            pod_cidr="10.244.0.0/24",
            provider_id="local://worker-1",
            taints=[ns(key="dedicated", value="platform", effect="NoSchedule")],
        ),
        status=ns(
            capacity={"cpu": "8", "memory": "32Gi", "pods": "110"},
            allocatable={"cpu": "7500m", "memory": "30Gi", "pods": "100"},
            addresses=[ns(type="InternalIP", address="10.0.0.10"), ns(type="Hostname", address="worker-1")],
            node_info=ns(
                os_image="Ubuntu",
                kernel_version="6.1",
                kubelet_version="v1.29.0",
                container_runtime_version="containerd://1.7",
                architecture="amd64",
                operating_system="linux",
            ),
            conditions=[
                ns(type="Ready", status="False", reason="KubeletNotReady", message="runtime down"),
                ns(type="MemoryPressure", status="True", reason="KubeletHasInsufficientMemory", message="memory pressure"),
            ],
        ),
    )
    monkeypatch.setattr(node, "get_k8s_client", Mock(return_value=fake_client))

    result = node.read_node("worker-1", namespace="ignored", cluster_id="cluster-a")

    assert result["namespace"] is None
    assert result["summary"]["capacity"]["cpu"] == "8"
    assert result["summary"]["allocatable"]["memory"] == "30Gi"
    assert result["summary"]["addresses"]["InternalIP"] == "10.0.0.10"
    assert result["summary"]["node_info"]["kubelet_version"] == "v1.29.0"
    assert result["taints"] == [{"key": "dedicated", "value": "platform", "effect": "NoSchedule"}]
    assert "Node is marked unschedulable; new pods will not be scheduled here." in result["diagnostics"]
    assert "Node Ready condition is False: KubeletNotReady - runtime down" in result["diagnostics"]
    assert "Node condition MemoryPressure is True: KubeletHasInsufficientMemory - memory pressure" in result["diagnostics"]
    assert "Node has taints; pods need matching tolerations to schedule here." in result["diagnostics"]


def test_read_pod_returns_restart_connection_and_probe_diagnostics(monkeypatch):
    core_client = Mock()
    apps_client = Mock()
    networking_client = Mock()
    container = ns(
        name="api",
        image="example/api:1",
        ports=[ns(name="http", container_port=8080, protocol="TCP")],
        resources=ns(requests={}, limits={}),
        liveness_probe=ns(http_get=ns(path="/", port=9090), initial_delay_seconds=1, period_seconds=10, timeout_seconds=1),
        readiness_probe=None,
        startup_probe=None,
    )
    core_client.read_namespaced_pod.return_value = ns(
        metadata=metadata(
            name="api-123",
            labels={"app": "api"},
            owners=[ns(kind="ReplicaSet", name="api-abc123")],
        ),
        spec=ns(node_name="worker-1", restart_policy="Always", containers=[container]),
        status=ns(
            phase="Running",
            pod_ip="10.244.0.5",
            container_statuses=[
                ns(
                    name="api",
                    ready=False,
                    restart_count=3,
                    state=ns(waiting=ns(reason="CrashLoopBackOff", message="back-off"), terminated=None),
                    last_state=ns(terminated=ns(reason="Error", exit_code=1)),
                )
            ],
        ),
    )
    core_client.list_namespaced_service.return_value = ns(
        items=[
            ns(
                metadata=metadata(name="api"),
                spec=ns(type="ClusterIP", selector={"app": "api"}, ports=[ns(name="web", port=80, target_port=8081)]),
            )
        ]
    )
    core_client.list_namespaced_event.return_value = ns(
        items=[
            ns(
                involved_object=ns(kind="Pod", name="api-123"),
                type="Warning",
                reason="BackOff",
                message="Back-off restarting failed container",
                count=2,
            )
        ]
    )
    apps_client.read_namespaced_replica_set.return_value = ns(
        metadata=metadata(owners=[ns(kind="Deployment", name="api")])
    )
    networking_client.list_namespaced_ingress.return_value = ns(
        items=[
            ns(
                metadata=metadata(name="api-ing"),
                spec=ns(rules=[ns(http=ns(paths=[ns(backend=ns(service=ns(name="api")))]))]),
            )
        ]
    )
    monkeypatch.setattr(pod, "get_k8s_client", Mock(side_effect=[core_client, apps_client, networking_client]))

    result = pod.read_pod("api-123", "default", cluster_id="cluster-a")

    assert result["success"] is True
    assert result["summary"]["replica_set"] == "api-abc123"
    assert result["summary"]["deployment"] == "api"
    assert result["associated_resources"]["services"][0]["name"] == "api"
    assert result["associated_resources"]["ingresses"][0]["name"] == "api-ing"
    assert "Container api restarted 3 time(s)." in result["diagnostics"]
    assert "Container api is waiting: CrashLoopBackOff." in result["diagnostics"]
    assert "Container api last exited with code 1." in result["diagnostics"]
    assert "Container api is missing CPU or memory requests." in result["diagnostics"]
    assert "Container api has no readiness probe." in result["diagnostics"]
    assert "liveness probe port 9090 does not match a declared container port." in result["diagnostics"]
    assert "liveness probe has no specific health path; verify the app exposes that path." in result["diagnostics"]
    assert "Service api targetPort 8081 does not match pod container ports ['8080']." in result["diagnostics"]
    assert "Warning event BackOff: Back-off restarting failed container" in result["diagnostics"]


def test_read_service_summarizes_endpoint_and_port_mismatch(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_service.return_value = ns(
        metadata=metadata(name="api", labels={"app": "api"}),
        spec=ns(type="ClusterIP", cluster_ip="10.96.0.10", selector={"app": "api"}, ports=[ns(name="http", protocol="TCP", port=80, target_port=9090)]),
    )
    fake_client.read_namespaced_endpoints.return_value = ns(
        metadata=metadata(name="api"),
        subsets=[ns(addresses=[], not_ready_addresses=[ns(ip="10.244.0.9")], ports=[ns(name="http", port=80, protocol="TCP")])],
    )
    fake_client.list_namespaced_pod.return_value = ns(
        items=[ns(metadata=metadata(name="api-pod", labels={"app": "api"}), spec=ns(containers=[ns(ports=[ns(name="http", container_port=8080)])]), status=ns(phase="Running"))]
    )
    monkeypatch.setattr(service, "get_k8s_client", Mock(return_value=fake_client))

    result = service.read_service("api", "default", "cluster-a")

    assert result["ports"][0]["target_port"] == "9090"
    assert result["endpoints"]["not_ready_addresses"] == ["10.244.0.9"]
    assert "Service api has no ready endpoint addresses." in result["diagnostics"]
    assert "Service targetPort 9090 does not match matched pod container ports ['8080', 'http']." in result["diagnostics"]


def test_read_deployment_flags_replicas_selector_resources_and_probe_path(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_deployment.return_value = ns(
        metadata=metadata(name="api"),
        spec=ns(
            replicas=2,
            selector=ns(match_labels={"app": "api"}),
            template=ns(
                metadata=ns(labels={"app": "other"}),
                spec=ns(
                    containers=[
                        ns(
                            name="api",
                            image="example/api:1",
                            ports=[ns(name="http", container_port=8080)],
                            resources=ns(requests={"cpu": "100m"}, limits={}),
                            liveness_probe=ns(http_get=ns(path="/", port=8080), initial_delay_seconds=None, period_seconds=None, timeout_seconds=None),
                            readiness_probe=None,
                            startup_probe=None,
                        )
                    ]
                ),
            ),
        ),
        status=ns(ready_replicas=1, available_replicas=0, updated_replicas=1, conditions=[]),
    )
    monkeypatch.setattr(deployment, "get_k8s_client", Mock(return_value=fake_client))

    result = deployment.read_deployment("api", "default")

    assert result["summary"]["ready_replicas"] == 1
    assert "Ready replicas 1 are below desired replicas 2." in result["diagnostics"]
    assert "Deployment selector does not fully match pod template labels." in result["diagnostics"]
    assert "Container api is missing CPU or memory requests." in result["diagnostics"]
    assert "Container api has no readiness probe." in result["diagnostics"]
    assert "liveness probe for container api may not target a real health path." in result["diagnostics"]


def test_read_replicaset_summarizes_owner_and_rollout(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_replica_set.return_value = ns(
        metadata=metadata(name="api-abc123", owners=[ns(kind="Deployment", name="api")]),
        spec=ns(
            replicas=3,
            selector=ns(match_labels={"app": "api"}),
            template=ns(
                metadata=ns(labels={"app": "other"}),
                spec=ns(containers=[ns(name="api", image="api:1", resources=ns(requests={}, limits={}), readiness_probe=None)]),
            ),
        ),
        status=ns(ready_replicas=1, available_replicas=0, fully_labeled_replicas=1),
    )
    monkeypatch.setattr(replicaset, "get_k8s_client", Mock(return_value=fake_client))

    result = replicaset.read_replicaset("api-abc123", "default")

    assert result["summary"]["deployment"] == "api"
    assert result["summary"]["replicas"] == 3
    assert "Ready replicas 1 are below desired replicas 3." in result["diagnostics"]
    assert "ReplicaSet selector does not fully match pod template labels." in result["diagnostics"]
    assert "Container api is missing CPU or memory requests." in result["diagnostics"]
    assert "Container api has no readiness probe." in result["diagnostics"]


def test_read_ingress_flags_missing_backend_service(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_ingress.return_value = ns(
        metadata=metadata(name="web"),
        spec=ns(ingress_class_name="nginx", tls=[], rules=[ns(host="web.example.com", http=ns(paths=[ns(path="/", path_type="Prefix", backend=ns(service=None))]))]),
    )
    monkeypatch.setattr(ingress, "get_k8s_client", Mock(return_value=fake_client))

    result = ingress.read_ingress("web", "default")

    assert result["rules"][0]["paths"][0]["service_name"] is None
    assert "Ingress path / has no backend service." in result["diagnostics"]


def test_read_configmap_returns_keys_without_values(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_config_map.return_value = ns(
        metadata=metadata(name="app-config"),
        data={"DATABASE_URL": "postgres://user:pass@db/app"},
        binary_data={"cert": "bytes"},
    )
    monkeypatch.setattr(configmap, "get_k8s_client", Mock(return_value=fake_client))

    result = configmap.read_configmap("app-config", "default")

    assert result["summary"]["data_keys"] == ["DATABASE_URL"]
    assert result["summary"]["binary_data_keys"] == ["cert"]
    assert "postgres://" not in str(result)


def test_read_endpoints_summarizes_ready_and_not_ready_addresses(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_endpoints.return_value = ns(
        metadata=metadata(name="api"),
        subsets=[ns(addresses=[ns(ip="10.244.0.8")], not_ready_addresses=[ns(ip="10.244.0.9")], ports=[ns(name="http", port=8080, protocol="TCP")])],
    )
    monkeypatch.setattr(endpoints, "get_k8s_client", Mock(return_value=fake_client))

    result = endpoints.read_endpoints("api", "default")

    assert result["subsets"][0]["ready_addresses"] == ["10.244.0.8"]
    assert result["subsets"][0]["not_ready_addresses"] == ["10.244.0.9"]
    assert "Endpoints has 1 not-ready address(es)." in result["diagnostics"]


def test_read_hpa_summarizes_target_and_missing_metrics(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_horizontal_pod_autoscaler.return_value = ns(
        metadata=metadata(name="api-hpa"),
        spec=ns(scale_target_ref=ns(kind="Deployment", name="api"), min_replicas=2, max_replicas=5),
        status=ns(current_replicas=1, desired_replicas=3, current_metrics=[], conditions=[]),
    )
    monkeypatch.setattr(hpa, "get_k8s_client", Mock(return_value=fake_client))

    result = hpa.read_hpa("api-hpa", "default")

    assert result["summary"]["scale_target_ref"] == {"kind": "Deployment", "name": "api"}
    assert "HPA current replicas 1 differ from desired replicas 3." in result["diagnostics"]
    assert "HPA has no current metrics; check metrics-server availability and metric targets." in result["diagnostics"]


def test_read_statefulset_summarizes_service_and_replicas(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_stateful_set.return_value = ns(
        metadata=metadata(name="db"),
        spec=ns(
            service_name=None,
            replicas=3,
            template=ns(spec=ns(containers=[ns(name="db", image="db:1", resources=ns(requests={}, limits={}), readiness_probe=None)])),
        ),
        status=ns(ready_replicas=1, current_replicas=1, updated_replicas=1),
    )
    monkeypatch.setattr(statefulset, "get_k8s_client", Mock(return_value=fake_client))

    result = statefulset.read_statefulset("db", "default")

    assert result["summary"]["replicas"] == 3
    assert "Ready replicas 1 are below desired replicas 3." in result["diagnostics"]
    assert "StatefulSet has no serviceName; stable network identity may not work as expected." in result["diagnostics"]


def test_read_daemonset_summarizes_rollout_and_container_readiness(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_daemon_set.return_value = ns(
        metadata=metadata(name="node-agent"),
        spec=ns(
            selector=ns(match_labels={"app": "node-agent"}),
            template=ns(spec=ns(containers=[ns(name="agent", image="agent:1", resources=ns(requests={}, limits={}), readiness_probe=None)])),
        ),
        status=ns(
            desired_number_scheduled=3,
            current_number_scheduled=3,
            number_ready=1,
            updated_number_scheduled=2,
            number_unavailable=2,
        ),
    )
    monkeypatch.setattr(daemonset, "get_k8s_client", Mock(return_value=fake_client))

    result = daemonset.read_daemonset("node-agent", "default")

    assert result["summary"]["desired_number_scheduled"] == 3
    assert "DaemonSet ready pods 1 are below desired scheduled pods 3." in result["diagnostics"]
    assert "DaemonSet has 2 unavailable pod(s)." in result["diagnostics"]
    assert "Container agent is missing CPU or memory requests." in result["diagnostics"]
    assert "Container agent has no readiness probe." in result["diagnostics"]


def test_read_job_summarizes_failures_and_resource_requests(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_job.return_value = ns(
        metadata=metadata(name="migrate"),
        spec=ns(
            completions=1,
            parallelism=1,
            backoff_limit=3,
            template=ns(spec=ns(containers=[ns(name="migrate", image="job:1", resources=ns(requests={}, limits={}))])),
        ),
        status=ns(
            active=0,
            succeeded=0,
            failed=2,
            conditions=[ns(type="Failed", status="True", reason="BackoffLimitExceeded", message="Job has reached retry limit")],
        ),
    )
    monkeypatch.setattr(job, "get_k8s_client", Mock(return_value=fake_client))

    result = job.read_job("migrate", "default")

    assert result["summary"]["backoff_limit"] == 3
    assert "Job has 2 failed pod attempt(s)." in result["diagnostics"]
    assert "Job succeeded completions 0 are below desired completions 1." in result["diagnostics"]
    assert "Job failed: BackoffLimitExceeded - Job has reached retry limit" in result["diagnostics"]
    assert "Container migrate is missing CPU or memory requests." in result["diagnostics"]


def test_read_cronjob_summarizes_schedule_and_suspension(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_cron_job.return_value = ns(
        metadata=metadata(name="nightly"),
        spec=ns(
            schedule="0 0 * * *",
            time_zone="UTC",
            suspend=True,
            concurrency_policy="Forbid",
            successful_jobs_history_limit=3,
            failed_jobs_history_limit=1,
        ),
        status=ns(last_schedule_time=None, last_successful_time=None, active=[ns(kind="Job", name="nightly-1")]),
    )
    monkeypatch.setattr(cronjob, "get_k8s_client", Mock(return_value=fake_client))

    result = cronjob.read_cronjob("nightly", "default")

    assert result["summary"]["schedule"] == "0 0 * * *"
    assert result["summary"]["active_jobs"] == [{"kind": "Job", "name": "nightly-1"}]
    assert "CronJob is suspended and will not create new Jobs." in result["diagnostics"]
    assert "CronJob has no last schedule time; verify schedule, controller health, and time zone." in result["diagnostics"]


def test_read_serviceaccount_counts_secret_references_without_names(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_service_account.return_value = ns(
        metadata=metadata(name="builder"),
        automount_service_account_token=True,
        secrets=[ns(name="builder-token-secret")],
        image_pull_secrets=[ns(name="registry-secret")],
    )
    monkeypatch.setattr(serviceaccount, "get_k8s_client", Mock(return_value=fake_client))

    result = serviceaccount.read_serviceaccount("builder", "default")

    assert result["summary"]["secret_ref_count"] == 1
    assert result["summary"]["image_pull_secret_ref_count"] == 1
    assert "builder-token-secret" not in str(result)
    assert "registry-secret" not in str(result)
    assert "ServiceAccount automounts API tokens; verify pods using it need Kubernetes API access." in result["diagnostics"]


def test_read_role_summarizes_rules_and_flags_wildcards(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_role.return_value = ns(
        metadata=metadata(name="developer"),
        rules=[
            ns(api_groups=[""], resources=["pods"], verbs=["get", "list"], resource_names=["api"], non_resource_urls=[]),
            ns(api_groups=["apps"], resources=["*"], verbs=["*"], resource_names=[], non_resource_urls=[]),
        ],
    )
    monkeypatch.setattr(role, "get_k8s_client", Mock(return_value=fake_client))

    result = role.read_role("developer", "default")

    assert result["summary"]["rule_count"] == 2
    assert result["rules"][0]["resource_names_count"] == 1
    assert "Role contains wildcard verbs or resources; verify this is intended." in result["diagnostics"]


def test_read_rolebinding_summarizes_subjects_and_role_ref(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_role_binding.return_value = ns(
        metadata=metadata(name="developer-binding"),
        role_ref=ns(api_group="rbac.authorization.k8s.io", kind="ClusterRole", name="view"),
        subjects=[ns(kind="ServiceAccount", name="builder", namespace="default")],
    )
    monkeypatch.setattr(rolebinding, "get_k8s_client", Mock(return_value=fake_client))

    result = rolebinding.read_rolebinding("developer-binding", "default")

    assert result["summary"]["role_ref"]["kind"] == "ClusterRole"
    assert result["subjects"] == [{"kind": "ServiceAccount", "name": "builder", "namespace": "default"}]
    assert "RoleBinding grants a ClusterRole within this namespace; verify scope and permissions." in result["diagnostics"]


def test_read_persistent_volume_and_claim_summaries(monkeypatch):
    core_client = Mock()
    core_client.read_persistent_volume.return_value = ns(
        metadata=metadata(name="pv-api", namespace=None),
        spec=ns(storage_class_name="standard", capacity={"storage": "10Gi"}, access_modes=["ReadWriteOnce"], claim_ref=ns(namespace="default", name="api-data")),
        status=ns(phase="Released"),
    )
    core_client.read_namespaced_persistent_volume_claim.return_value = ns(
        metadata=metadata(name="api-data"),
        spec=ns(storage_class_name="standard", volume_name="pv-api", access_modes=["ReadWriteOnce"], resources=ns(requests={"storage": "10Gi"})),
        status=ns(phase="Pending"),
    )
    monkeypatch.setattr(persistentvolume, "get_k8s_client", Mock(return_value=core_client))
    monkeypatch.setattr(persistentvolumeclaim, "get_k8s_client", Mock(return_value=core_client))

    pv_result = persistentvolume.read_persistentvolume("pv-api", namespace="ignored")
    pvc_result = persistentvolumeclaim.read_persistentvolumeclaim("api-data", "default")

    assert pv_result["namespace"] is None
    assert pv_result["summary"]["claim"] == {"namespace": "default", "name": "api-data"}
    assert "PersistentVolume phase is Released." in pv_result["diagnostics"]
    assert pvc_result["summary"]["requests"] == {"storage": "10Gi"}
    assert "PersistentVolumeClaim phase is Pending; pods using it may not start." in pvc_result["diagnostics"]


def test_resource_reader_returns_error_when_kubernetes_client_raises(monkeypatch):
    fake_client = Mock()
    fake_client.read_namespaced_service.side_effect = ApiException(reason="not found")
    monkeypatch.setattr(service, "get_k8s_client", Mock(return_value=fake_client))

    result = service.read_service("missing", "default")

    assert result["success"] is False
    assert result["error"]["type"] == "ApiException"
    assert "not found" in result["error"]["message"]
