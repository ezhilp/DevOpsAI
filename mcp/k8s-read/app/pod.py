from typing import Any, cast
from kubernetes.client.models.v1_pod import V1Pod
from kubernetes.client.exceptions import ApiException
from app.connections import APPS_API, get_k8s_client

# =========================
# POD DETAILS
# =========================
def get_pod_details(namespace: str,
                    pod_name: str,
                    cluster_id: str | None= None) -> dict[str, Any]:

    core = get_k8s_client()
    result: dict[str, Any] = {
            "success": False,
            "cluster_id": cluster_id,
            "pod": None,
            "containers": [],
            "events": []
        }

    try:

        pod = cast(
            V1Pod,
            core.read_namespaced_pod(
                name=pod_name,
                namespace=namespace
            )
        )

        result = {
            "pod": {
                "name": pod.metadata.name if pod.metadata else None,
                "namespace": pod.metadata.namespace if pod.metadata else None,
                "node": pod.spec.node_name if pod.spec else None,
                "phase": pod.status.phase if pod.status else None,
                "pod_ip": pod.status.pod_ip if pod.status else None,
                "restart_policy": pod.spec.restart_policy if pod.spec else None,

                # Add labels and annotations
                "labels": pod.metadata.labels if pod.metadata and pod.metadata.labels else {},
                "annotations": pod.metadata.annotations if pod.metadata and pod.metadata.annotations else {},
            },
            "containers": [],
            "events": []
        }

        containers = (
            pod.spec.containers
            if pod.spec and pod.spec.containers
            else []
        )

        container_statuses = (
            pod.status.container_statuses
            if pod.status and pod.status.container_statuses
            else []
        )

        #
        # Container details
        #
        for container in containers:

            container_status = None

            for status in container_statuses:
                if status.name == container.name:
                    container_status = status
                    break

            container_data = {
                "name": container.name,
                "image": container.image,
                "resources": {
                    "requests": {
                        "cpu": (
                            container.resources.requests.get("cpu")
                            if container.resources.requests
                            else None
                        ),
                        "memory": (
                            container.resources.requests.get("memory")
                            if container.resources.requests
                            else None
                        )
                    },
                    "limits": {
                        "cpu": (
                            container.resources.limits.get("cpu")
                            if container.resources.limits
                            else None
                        ),
                        "memory": (
                            container.resources.limits.get("memory")
                            if container.resources.limits
                            else None
                        )
                    }
                },
                "probes": {
                    "liveness_probe": (
                        container.liveness_probe.to_dict()
                        if container.liveness_probe
                        else None
                    ),
                    "readiness_probe": (
                        container.readiness_probe.to_dict()
                        if container.readiness_probe
                        else None
                    ),
                    "startup_probe": (
                        container.startup_probe.to_dict()
                        if container.startup_probe
                        else None
                    )
                },
                "runtime_status": {}
            }

            #
            # Runtime / restart details
            #
            if container_status:

                runtime_status = {
                    "ready": container_status.ready,
                    "restart_count": container_status.restart_count,
                    "image_id": container_status.image_id
                }

                #
                # Current state
                #
                if container_status.state:

                    if container_status.state.running:
                        runtime_status["current_state"] = {
                            "type": "running",
                            "started_at": str(
                                container_status.state.running.started_at
                            )
                        }

                    elif container_status.state.waiting:
                        runtime_status["current_state"] = {
                            "type": "waiting",
                            "reason": container_status.state.waiting.reason,
                            "message": container_status.state.waiting.message
                        }

                    elif container_status.state.terminated:
                        runtime_status["current_state"] = {
                            "type": "terminated",
                            "reason": (
                                container_status.state.terminated.reason
                            ),
                            "message": (
                                container_status.state.terminated.message
                            ),
                            "exit_code": (
                                container_status.state.terminated.exit_code
                            ),
                            "started_at": str(
                                container_status.state.terminated.started_at
                            ),
                            "finished_at": str(
                                container_status.state.terminated.finished_at
                            )
                        }

                #
                # Previous state (very important for restart analysis)
                #
                if (
                    container_status.last_state
                    and container_status.last_state.terminated
                ):

                    terminated = container_status.last_state.terminated

                    runtime_status["last_termination"] = {
                        "reason": terminated.reason,
                        "message": terminated.message,
                        "exit_code": terminated.exit_code,
                        "signal": terminated.signal,
                        "container_id": terminated.container_id,
                        "started_at": str(terminated.started_at),
                        "finished_at": str(terminated.finished_at)
                    }

                container_data["runtime_status"] = runtime_status

            result["containers"].append(container_data)

        #
        # Events
        #
        events = core.list_namespaced_event(namespace=namespace)

        for event in events.items:

            if (
                event.involved_object.kind == "Pod"
                and event.involved_object.name == pod_name
            ):

                result["events"].append({
                    "type": event.type,
                    "reason": event.reason,
                    "message": event.message,
                    "count": event.count,
                    "first_timestamp": str(event.first_timestamp),
                    "last_timestamp": str(event.last_timestamp)
                })

    except ApiException as e:
        result["error"] = {
            "type": type(e).__name__,
            "message": str(e),
        }

    except Exception as e:
        result["error"] = {
            "type": type(e).__name__,
            "message": str(e),
        }

    return result

# =========================
# Pod Deployment details
# =========================
def get_pod_deployment(namespace: str,
                       pod_name: str,
                       cluster_id: str | None= None) -> dict[str, Any]:

    core = get_k8s_client()
    apps = get_k8s_client(APPS_API)

    result: dict[str, Any] = {
            "success": False,
            "cluster_id": cluster_id,
            "pod": pod_name,
            "replica_set": None,
            "deployment": None
        }
    
    try:
        # Get Pod
        pod = core.read_namespaced_pod(
            name=pod_name,
            namespace=namespace
        )

        # Step 1: Pod -> ReplicaSet
        replica_set_name = None

        for owner in pod.metadata.owner_references or []:
            if owner.kind == "ReplicaSet":
                replica_set_name = owner.name
                break

        if not replica_set_name:
            return {
                "pod": pod_name,
                "deployment": None,
                "message": "Pod not owned by ReplicaSet"
            }

        # Step 2: ReplicaSet -> Deployment
        rs = apps.read_namespaced_replica_set(
            name=replica_set_name,
            namespace=namespace
        )

        deployment_name = None

        for owner in rs.metadata.owner_references or []:
            if owner.kind == "Deployment":
                deployment_name = owner.name
                break
        
        result["deployment"] = deployment_name
        result["replica_set"] = replica_set_name
        
    except ApiException as e:
        result["error"] = {
            "type": type(e).__name__,
            "message": str(e),
        }

    except Exception as e:
        result["error"] = {
            "type": type(e).__name__,
            "message": str(e),
        }

    return result