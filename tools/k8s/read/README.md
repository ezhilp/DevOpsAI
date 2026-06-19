# Kubernetes Read MCP Server

This MCP server reads compact Kubernetes troubleshooting summaries so DevOpsAI agents can reason over current cluster state without dumping full resource objects.

The public MCP surface is intentionally small:

- `read_get_resource_details(resource_type, name, namespace=None, cluster_id=None)`
- `read_list_supported_resource_types()`

Supported resource types are `pod`, `node`, `deployment`, `replicaset`, `service`, `statefulset`, `daemonset`, `job`, `cronjob`, `horizontalpodautoscaler`, `configmap`, `serviceaccount`, `role`, `rolebinding`, `ingress`, `endpoints`, `persistentvolume`, and `persistentvolumeclaim`. Common aliases such as `po`, `no`, `nodes`, `deploy`, `rs`, `svc`, `sts`, `ds`, `jobs`, `cj`, `hpa`, `cm`, `sa`, `rb`, `ing`, `endpoint`, `pv`, and `pvc` are accepted.

Sensitive resources such as `secret` are not implemented.

Responses focus on debugging signals:

- pod restarts, waiting states, warning events, resource requests, and probe configuration
- Node schedulability, taints, conditions, capacity, allocatable resources, and kubelet/runtime info
- Service selector, endpoint readiness, and targetPort-to-container-port mismatches
- Ingress host/path/backend routing
- Deployment, ReplicaSet, StatefulSet, and DaemonSet rollout readiness and selector/template mismatches
- Job and CronJob completion, retry, schedule, and suspension state
- ServiceAccount token automount and secret reference counts without secret names
- Role and RoleBinding RBAC summaries
- PVC/PV binding state and storage requests
- HPA target and current metrics availability

## Local Setup

Create a Python environment:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the server:

```powershell
uvicorn app.server:app --host 127.0.0.1 --port 8000
```

More Python setup details are in [../../../docs/setup/python.md](../../../docs/setup/python.md).

## Docker

Start with Docker Compose:

```powershell
docker compose up -d
```

Build the image:

```powershell
docker build -t mcp-k8s-read:v0.0.1 .
```

Run tests during Docker build:

```powershell
docker build --progress=plain --build-arg CACHE_BUST=$(Get-Date -Format yyyyMMddHHmmss) --target test -t k8s-read .
```

## Local Cluster Access from Docker

If the container connects to a local Kubernetes cluster, update the kubeconfig used by the container so the API server is reachable from Docker.

Example:

```yaml
server: https://host.docker.internal:6445
insecure-skip-tls-verify: true
```

Use the actual API port from your local cluster configuration. The standard DevOpsAI k3d setup uses `6445`; see [../../../docs/setup/cluster.md](../../../docs/setup/cluster.md).
