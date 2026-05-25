{
    "namespace": pod.metadata.namespace,
    "pod": pod.metadata.name,
    "node": pod.spec.node_name,
    "phase": pod.status.phase,
    "restart_policy": pod.spec.restart_policy,
    "containers": [
        {
            "name": c.name,
            "image": c.image,
            "resources": c.resources,
            "liveness_probe": c.liveness_probe,
            "readiness_probe": c.readiness_probe,
        }
        for c in pod.spec.containers
    ],
    "container_statuses": [
        {
            "name": s.name,
            "ready": s.ready,
            "restart_count": s.restart_count,
            "state": s.state,
            "last_state": s.last_state,
        }
        for s in pod.status.container_statuses or []
    ]
}


pod.metadata.name
pod.metadata.namespace
pod.status.phase
pod.status.reason
pod.status.message
pod.status.start_time

pod.status.container_statuses

container.last_state.terminated.reason
container.last_state.terminated.exit_code
container.last_state.terminated.started_at
container.last_state.terminated.finished_at
container.last_state.terminated.message

event.reason
event.message
event.type
event.count
event.first_timestamp
event.last_timestamp


OOMKilled
Error
Completed
ContainerCannotRun
CrashLoopBackOff
ImagePullBackOff