from __future__ import annotations

from typing import Any

from app.common import (
    container_ports,
    labels_match,
    metadata_summary,
    object_error,
    probe_summary,
    resource_requirements,
    safe_items,
)
from app.connections import APPS_API, CORE_API, NETWORKING_API, get_k8s_client


def read_pod(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one pod with compact runtime, related traffic, event, and restart diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'pod'")

    try:
        core = get_k8s_client(api_type=CORE_API, cluster_id=cluster_id)
        apps = get_k8s_client(api_type=APPS_API, cluster_id=cluster_id)
        networking = get_k8s_client(api_type=NETWORKING_API, cluster_id=cluster_id)
        pod = core.read_namespaced_pod(name=name, namespace=namespace)
        labels = metadata_summary(pod)["labels"]
        containers = list(getattr(getattr(pod, "spec", None), "containers", None) or [])
        statuses = {
            getattr(status, "name", ""): status
            for status in getattr(getattr(pod, "status", None), "container_statuses", None) or []
        }
        services = _matching_services(core, namespace, labels)
        ingresses = _matching_ingresses(networking, namespace, {svc["name"] for svc in services})
        replica_set = _owning_replica_set(pod)
        deployment = _owning_deployment(apps, replica_set, namespace)
        events = _pod_events(core, namespace, name)
        container_summaries = [_container_summary(container, statuses.get(container.name)) for container in containers]
        diagnostics = _pod_diagnostics(pod, container_summaries, events, services)

        return {
            "success": True,
            "resource_type": "pod",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(pod),
                "node": getattr(getattr(pod, "spec", None), "node_name", None),
                "phase": getattr(getattr(pod, "status", None), "phase", None),
                "pod_ip": getattr(getattr(pod, "status", None), "pod_ip", None),
                "restart_policy": getattr(getattr(pod, "spec", None), "restart_policy", None),
                "replica_set": replica_set,
                "deployment": deployment,
            },
            "containers": container_summaries,
            "associated_resources": {
                "services": services,
                "ingresses": ingresses,
            },
            "events": events[:8],
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(
            resource_type="pod",
            name=name,
            namespace=namespace,
            cluster_id=cluster_id,
            exc=exc,
        )


def _container_summary(container: Any, status: Any | None) -> dict[str, Any]:
    state = getattr(status, "state", None)
    last_state = getattr(status, "last_state", None)
    return {
        "name": getattr(container, "name", None),
        "image": getattr(container, "image", None),
        "ports": [
            {
                "name": getattr(port, "name", None),
                "container_port": getattr(port, "container_port", None),
                "protocol": getattr(port, "protocol", None),
            }
            for port in getattr(container, "ports", None) or []
        ],
        "resources": resource_requirements(container),
        "probes": {
            "liveness": probe_summary(getattr(container, "liveness_probe", None)),
            "readiness": probe_summary(getattr(container, "readiness_probe", None)),
            "startup": probe_summary(getattr(container, "startup_probe", None)),
        },
        "runtime": {
            "ready": getattr(status, "ready", None),
            "restart_count": getattr(status, "restart_count", None),
            "waiting_reason": getattr(getattr(state, "waiting", None), "reason", None) if state else None,
            "waiting_message": getattr(getattr(state, "waiting", None), "message", None) if state else None,
            "terminated_reason": getattr(getattr(state, "terminated", None), "reason", None) if state else None,
            "last_exit_code": getattr(getattr(last_state, "terminated", None), "exit_code", None),
            "last_reason": getattr(getattr(last_state, "terminated", None), "reason", None),
        },
    }


def _matching_services(core: Any, namespace: str, labels: dict[str, str]) -> list[dict[str, Any]]:
    services = []
    for service in safe_items(core.list_namespaced_service(namespace=namespace)):
        spec = getattr(service, "spec", None)
        selector = dict(getattr(spec, "selector", None) or {})
        if not labels_match(labels, selector):
            continue
        services.append(
            {
                "name": getattr(getattr(service, "metadata", None), "name", None),
                "type": getattr(spec, "type", None),
                "selector": selector,
                "ports": [
                    {
                        "name": getattr(port, "name", None),
                        "port": getattr(port, "port", None),
                        "target_port": str(getattr(port, "target_port", None))
                        if getattr(port, "target_port", None) is not None
                        else None,
                    }
                    for port in getattr(spec, "ports", None) or []
                ],
            }
        )
    return services


def _matching_ingresses(networking: Any, namespace: str, service_names: set[str]) -> list[dict[str, Any]]:
    ingresses = []
    for ingress in safe_items(networking.list_namespaced_ingress(namespace=namespace)):
        names = set()
        for rule in getattr(getattr(ingress, "spec", None), "rules", None) or []:
            for path in getattr(getattr(rule, "http", None), "paths", None) or []:
                service = getattr(getattr(path, "backend", None), "service", None)
                if getattr(service, "name", None):
                    names.add(service.name)
        if names & service_names:
            ingresses.append(
                {
                    "name": getattr(getattr(ingress, "metadata", None), "name", None),
                    "backend_services": sorted(names & service_names),
                }
            )
    return ingresses


def _owning_replica_set(pod: Any) -> str | None:
    for owner in getattr(getattr(pod, "metadata", None), "owner_references", None) or []:
        if getattr(owner, "kind", None) == "ReplicaSet":
            return getattr(owner, "name", None)
    return None


def _owning_deployment(apps: Any, replica_set_name: str | None, namespace: str) -> str | None:
    if not replica_set_name:
        return None
    replica_set = apps.read_namespaced_replica_set(name=replica_set_name, namespace=namespace)
    for owner in getattr(getattr(replica_set, "metadata", None), "owner_references", None) or []:
        if getattr(owner, "kind", None) == "Deployment":
            return getattr(owner, "name", None)
    return None


def _pod_events(core: Any, namespace: str, pod_name: str) -> list[dict[str, Any]]:
    events = []
    for event in safe_items(core.list_namespaced_event(namespace=namespace)):
        involved = getattr(event, "involved_object", None)
        if getattr(involved, "kind", None) != "Pod" or getattr(involved, "name", None) != pod_name:
            continue
        events.append(
            {
                "type": getattr(event, "type", None),
                "reason": getattr(event, "reason", None),
                "message": getattr(event, "message", None),
                "count": getattr(event, "count", None),
            }
        )
    return events


def _pod_diagnostics(
    pod: Any,
    containers: list[dict[str, Any]],
    events: list[dict[str, Any]],
    services: list[dict[str, Any]],
) -> list[str]:
    diagnostics = []
    phase = getattr(getattr(pod, "status", None), "phase", None)
    if phase not in {None, "Running", "Succeeded"}:
        diagnostics.append(f"Pod phase is {phase}; inspect events and container runtime state.")
    declared_ports = {port for container in containers for port in [str(p["container_port"]) for p in container["ports"] if p["container_port"] is not None]}
    for container in containers:
        runtime = container["runtime"]
        if runtime["restart_count"] and runtime["restart_count"] > 0:
            diagnostics.append(f"Container {container['name']} restarted {runtime['restart_count']} time(s).")
        if runtime["waiting_reason"]:
            diagnostics.append(f"Container {container['name']} is waiting: {runtime['waiting_reason']}.")
        if runtime["last_exit_code"] not in {None, 0}:
            diagnostics.append(f"Container {container['name']} last exited with code {runtime['last_exit_code']}.")
        requests = container["resources"]["requests"]
        if not requests.get("cpu") or not requests.get("memory"):
            diagnostics.append(f"Container {container['name']} is missing CPU or memory requests.")
        if not container["probes"]["readiness"]:
            diagnostics.append(f"Container {container['name']} has no readiness probe.")
        for probe_name, probe in container["probes"].items():
            if probe and probe["http_port"] and probe["http_port"] not in declared_ports:
                diagnostics.append(f"{probe_name} probe port {probe['http_port']} does not match a declared container port.")
            if probe and probe["http_path"] in {None, "", "/"}:
                diagnostics.append(f"{probe_name} probe has no specific health path; verify the app exposes that path.")
    for service in services:
        for port in service["ports"]:
            target = port["target_port"]
            if target and target not in declared_ports:
                diagnostics.append(f"Service {service['name']} targetPort {target} does not match pod container ports {sorted(declared_ports)}.")
    for event in events:
        if event["type"] == "Warning":
            diagnostics.append(f"Warning event {event['reason']}: {event['message']}")
    return diagnostics
