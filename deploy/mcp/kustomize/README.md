# Kustomize Deployment

This folder contains Kubernetes manifests, components, overlays, and examples for deploying DevOpsAI services.

Start with:

* [Local cluster setup](../../../docs/setup/cluster.md)
* [Configuration](docs/configuration.md)
* [Lifecycle](docs/lifecycle.md)

Use the `overlays/local` folder for local development and the `examples/prod` folder as a starting point for production-style configuration.

The base deploys the direct Kubernetes MCP servers, including `mcp-k8s-read`, `mcp-k8s-action`, and `mcp-k8s-admin`. MCP Jungle is kept as an optional component at `components/mcp-jungle`; add that component to an overlay to route through MCP Jungle, and remove the component entry to deploy without it.

MCPs can be exposed individually with the ingress component, where each endpoint can be protected separately. Alternatively, keep the MCP services internal and expose only MCP Jungle; MCP Jungle should call the MCP services by Kubernetes service name inside the cluster.

Always protect any exposed MCP endpoint with a proven external authentication and authorization layer, such as NGINX auth or an equivalent ingress/gateway control. Authentication is not embedded in MCP server code so the services remain portable.

Each MCP mounts its own kubeconfig secret. Use separate kubeconfigs and Kubernetes RBAC permissions per MCP capability so read, action, and admin tools cannot exceed the privileges they were given.
