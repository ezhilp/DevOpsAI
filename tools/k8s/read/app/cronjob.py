from __future__ import annotations

from typing import Any

from app.common import metadata_summary, object_error
from app.connections import BATCH_API, get_k8s_client


def read_cronjob(name: str, namespace: str | None, cluster_id: str | None = None) -> dict[str, Any]:
    """Read one CronJob with schedule, suspension, active job, and run history diagnostics."""
    if not namespace:
        raise ValueError("namespace is required for resource_type 'cronjob'")
    try:
        batch = get_k8s_client(api_type=BATCH_API, cluster_id=cluster_id)
        cronjob = batch.read_namespaced_cron_job(name=name, namespace=namespace)
        spec = getattr(cronjob, "spec", None)
        status = getattr(cronjob, "status", None)
        diagnostics = []
        if getattr(spec, "suspend", None):
            diagnostics.append("CronJob is suspended and will not create new Jobs.")
        if not getattr(status, "last_schedule_time", None):
            diagnostics.append("CronJob has no last schedule time; verify schedule, controller health, and time zone.")
        return {
            "success": True,
            "resource_type": "cronjob",
            "name": name,
            "namespace": namespace,
            "cluster_id": cluster_id,
            "summary": {
                **metadata_summary(cronjob),
                "schedule": getattr(spec, "schedule", None),
                "time_zone": getattr(spec, "time_zone", None),
                "suspend": getattr(spec, "suspend", None),
                "concurrency_policy": getattr(spec, "concurrency_policy", None),
                "successful_jobs_history_limit": getattr(spec, "successful_jobs_history_limit", None),
                "failed_jobs_history_limit": getattr(spec, "failed_jobs_history_limit", None),
                "last_schedule_time": getattr(status, "last_schedule_time", None),
                "last_successful_time": getattr(status, "last_successful_time", None),
                "active_jobs": [
                    {"kind": getattr(ref, "kind", None), "name": getattr(ref, "name", None)}
                    for ref in getattr(status, "active", None) or []
                ],
            },
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        return object_error(resource_type="cronjob", name=name, namespace=namespace, cluster_id=cluster_id, exc=exc)
