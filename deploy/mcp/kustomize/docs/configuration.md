## MCP Servers

The base kustomization deploys direct Kubernetes MCP services:

* `mcp-k8s-read` for read-only Kubernetes inspection.
* `mcp-k8s-action` for scoped Kubernetes actions such as scale and rollout restart.
* `mcp-k8s-admin` for generic admin operations.

Each deployment mounts its own kubeconfig secret at `/home/appuser/.kube/config`. Local overlays can generate `mcp-k8s-read-kubeconfig`, `mcp-k8s-action-kubeconfig`, and `mcp-k8s-admin-kubeconfig`; production overlays should provide equivalent secrets through their normal secret-management flow.

Keep those kubeconfig files separate by MCP capability. This allows a centrally hosted kubeconfig to include multiple clusters and different users or contexts with different privileges, while still preventing an MCP from doing more than its kubeconfig and Kubernetes RBAC allow. For example, the read MCP can use a read-only user, the action MCP can use a user limited to operational actions such as scaling or rollout restart, and the admin MCP can use a more privileged user only where that capability is explicitly required.

Use `examples/prod` and `overlays/local` as references, then override image names, tags, hosts, namespaces, kubeconfig secrets, and MCP Jungle settings as needed for your environment.

## Exposure Patterns

There are two supported ways to expose MCP traffic.

Always protect exposed MCP endpoints. Use ingress, gateway, service-mesh, or platform controls for authentication and authorization, such as NGINX external auth where NGINX Ingress is used, or another proven auth layer appropriate for your environment. Authentication is intentionally not embedded in the MCP server code so the MCP services stay portable across local, cluster, and gateway-based deployments.

### Direct MCP Ingress

Use the `components/ingress` component when each MCP should be exposed individually. In this mode each MCP endpoint can be protected separately with its own ingress host, network policy, auth policy, gateway policy, or external access controls.

The direct ingress component does not rewrite or manipulate paths. It forwards `/mcp` to each MCP service as-is. Override the ingress hosts in your overlay, as shown by `patches-mcp-ingress-hosts.yaml` in the local and prod examples.

### MCP Jungle Gateway

If you do not want to expose each MCP individually, omit the direct MCP ingress and enable `components/mcp-jungle` instead. MCP Jungle should consume the MCP services through in-cluster service DNS, for example:

```text
http://mcp-k8s-read/mcp
http://mcp-k8s-action/mcp
http://mcp-k8s-admin/mcp
```

In this mode, expose and protect only the MCP Jungle endpoint. This keeps the individual MCP services internal to the cluster while centralizing endpoint protection at MCP Jungle.

## Optional MCP Jungle

MCP Jungle is available as the standalone component `components/mcp-jungle`. Enable it by adding the component to an overlay:

```yaml
components:
  - ../../components/mcp-jungle/
```

Remove that single component entry to return to direct MCP service deployment. The component owns the MCP Jungle deployment, its PostgreSQL backing store, service, and `/v0` ingress route.
