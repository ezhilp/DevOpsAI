from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error, resource_requirements
from app.connections import BATCH_API, get_k8s_client


def read_job(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one Job with completion, failure, pod template, and retry diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'job'")
    try:
        batch = get_k8s_client(api_type=BATCH_API, cluster_id=cluster_id)
        job = batch.read_namespaced_job(name=name, namespace=namespace)
        spec = getattr(job, "spec", None)
        status = getattr(job, "status", None)
        pod_spec = getattr(getattr(spec, "template", None), "spec", None)
        containers = [
            {
                "name": getattr(container, "name", None),
                "image": getattr(container, "image", None),
                "resources": resource_requirements(container),
            }
            for container in getattr(pod_spec, "containers", None) or []
        ]
        diagnostics = _job_diagnostics(spec, status, containers)
        return {
            "success": True,
            "resource_type": "job",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(job),
                "completions": getattr(spec, "completions", None),
                "parallelism": getattr(spec, "parallelism", None),
                "backoff_limit": getattr(spec, "backoff_limit", None),
                "active": getattr(status, "active", None),
                "succeeded": getattr(status, "succeeded", None),
                "failed": getattr(status, "failed", None),
                "conditions": [
                    {
                        "type": getattr(condition, "type", None),
                        "status": getattr(condition, "status", None),
                        "reason": getattr(condition, "reason", None),
                        "message": getattr(condition, "message", None),
                    }
                    for condition in getattr(status, "conditions", None) or []
                ],
            },
            "containers": containers,
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="job", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)


def _job_diagnostics(spec: Any, status: Any, containers: list[dict[str, Any]]) -> list[str]:
    diagnostics = []
    failed = getattr(status, "failed", None) or 0
    succeeded = getattr(status, "succeeded", None) or 0
    completions = getattr(spec, "completions", None) or 0
    if failed:
        diagnostics.append(f"Job has {failed} failed pod attempt(s).")
    if completions and succeeded < completions:
        diagnostics.append(f"Job succeeded completions {succeeded} are below desired completions {completions}.")
    for condition in getattr(status, "conditions", None) or []:
        if getattr(condition, "type", None) == "Failed" and getattr(condition, "status", None) == "True":
            diagnostics.append(f"Job failed: {getattr(condition, 'reason', None)} - {getattr(condition, 'message', None)}")
    for container in containers:
        requests = container["resources"]["requests"]
        if not requests.get("cpu") or not requests.get("memory"):
            diagnostics.append(f"Container {container['name']} is missing CPU or memory requests.")
    return diagnostics
