# Functionality

This MCP server exposes read-only Kubernetes troubleshooting data for DevOpsAI reasoning agents.

All tools must remain read-only:
- Do not create, patch, update, delete, restart, scale, drain, cordon, or uncordon resources.
- Return structured dictionaries with `success`, `cluster_id`, compact resource summaries, `diagnostics`, and `error` details when failures occur.
- Accept `cluster_id` as optional input. If not provided, use the default Kubernetes client context.
- Do not return full Kubernetes object dumps.
- Do not support sensitive resources such as Secrets.

## read_get_resource_details

* Input
    - `resource_type`
        - supported values and aliases:
            - `pod`, `po`, `pods`
            - `node`, `no`, `nodes`
            - `deployment`, `deploy`, `deployments`
            - `replicaset`, `rs`, `replicasets`, `replica set`
            - `service`, `svc`, `services`
            - `statefulset`, `sts`, `statefulsets`
            - `daemonset`, `ds`, `daemonsets`
            - `job`, `jobs`
            - `cronjob`, `cj`, `cronjobs`
            - `horizontalpodautoscaler`, `hpa`, `horizontal pod autoscaler`, `horizontalpodautoscalers`
            - `configmap`, `cm`, `configmaps`
            - `serviceaccount`, `sa`, `service account`, `serviceaccounts`
            - `role`, `roles`
            - `rolebinding`, `rb`, `role binding`, `rolebindings`
            - `ingress`, `ing`, `ingresses`
            - `endpoints`, `endpoint`, `ep`
            - `persistentvolume`, `pv`, `persistent volume`, `persistentvolumes`
            - `persistentvolumeclaim`, `pvc`, `persistent volume claim`, `persistentvolumeclaims`
    - `name`
    - `namespace`
        - required for namespaced resources
        - ignored for `node` and `persistentvolume`
    - `cluster_id`
        - optional
* Action
    - Normalize the resource type.
    - Dispatch to the per-resource reader in `app/resources.py`.
    - Return a compact summary and diagnostics aimed at common deployment failures.

## read_list_supported_resource_types

* Action
    - Return the supported non-sensitive resource types and aliases.

## Resource Readers

* `app/pod.py`
    - Reads pod metadata, node, phase, pod IP, restart policy, containers, probes, warning events, matching Services, matching Ingresses, owning ReplicaSet, and owning Deployment.
    - Flags restarts, waiting containers, last non-zero exits, missing CPU or memory requests, missing readiness probes, weak health probe paths, probe port mismatches, Service targetPort mismatches, and warning events.
* `app/node.py`
    - Reads node labels, annotations, capacity, allocatable resources, addresses, taints, conditions, kubelet version, OS, kernel, and container runtime.
    - Flags unschedulable nodes, non-ready nodes, active pressure conditions, and taints that require matching pod tolerations.
* `app/deployment.py`
    - Reads rollout counts, selector, pod template labels, conditions, containers, resources, and probes.
    - Flags unavailable replicas, selector/template mismatches, missing resource requests, missing readiness probes, and likely invalid health paths.
* `app/replicaset.py`
    - Reads owning Deployment, rollout counts, selector, pod template labels, containers, resources, and readiness probes.
    - Flags missing Deployment ownership, unavailable replicas, selector/template mismatches, missing resource requests, and missing readiness probes.
* `app/service.py`
    - Reads Service type, cluster IP, selector, ports, matched pods, and Endpoints.
    - Flags missing selectors, selectors matching no pods, no ready endpoints, and targetPort mismatches.
* `app/statefulset.py`
    - Reads serviceName, replica counts, containers, resources, and readiness probes.
    - Flags unavailable replicas and missing serviceName.
* `app/daemonset.py`
    - Reads scheduled, ready, updated, and unavailable counts plus container resources and readiness probes.
    - Flags unavailable pods, low ready count, missing resource requests, and missing readiness probes.
* `app/job.py`
    - Reads completions, parallelism, backoff limit, active/succeeded/failed counts, conditions, and container resources.
    - Flags failed attempts, incomplete jobs, failed conditions, and missing resource requests.
* `app/cronjob.py`
    - Reads schedule, time zone, suspend state, concurrency policy, history limits, active Jobs, and last run timestamps.
    - Flags suspended CronJobs and CronJobs that have not scheduled.
* `app/hpa.py`
    - Reads scale target, replica range, current and desired replicas, and conditions.
    - Flags desired/current drift and missing current metrics.
* `app/configmap.py`
    - Reads metadata and key names only.
    - Does not return ConfigMap values.
* `app/serviceaccount.py`
    - Reads metadata, token automount setting, and secret reference counts.
    - Does not return referenced Secret names or token data.
* `app/role.py`
    - Reads compact RBAC rule summaries.
    - Flags wildcard verbs or resources.
* `app/rolebinding.py`
    - Reads role references and compact subject summaries.
    - Flags empty bindings and namespace-scoped bindings to ClusterRoles.
* `app/ingress.py`
    - Reads ingress class, TLS references, hosts, paths, and backend service ports.
    - Flags missing rules and missing backend services.
* `app/endpoints.py`
    - Reads ready and not-ready addresses and backend ports.
    - Flags no ready addresses and not-ready endpoints.
* `app/persistentvolume.py`
    - Reads PV phase, storage class, capacity, access modes, and claim reference.
    - Flags unusual PV phases.
* `app/persistentvolumeclaim.py`
    - Reads PVC phase, storage class, volume name, access modes, and storage requests.
    - Flags unbound PVCs that can prevent pods from starting.

## Error handling

* Kubernetes `ApiException`
    - Return an `error` object with exception type and message.
* General exceptions
    - Return an `error` object with exception type and message.
* Unsupported resource kind
    - Return a `ValueError` style error with supported resource kinds.

## Testing

Run the k8s-read test suite:

```powershell
cd tools\kubernetes\k8s-read
python -m pytest
```

Run syntax/import checks:

```powershell
python -m compileall app tests
```
