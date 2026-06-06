# Local setup in Docker Desktop Kubernetes

The local overlay generates kubeconfig secrets from `C:\Users\reach\.kube\config`, which is outside the overlay folder. Use Kustomize's unrestricted local file loader when rendering or applying it:

```powershell
kubectl kustomize kustomize\overlays\local\ --load-restrictor=LoadRestrictionsNone
kubectl kustomize kustomize\overlays\local\ --load-restrictor=LoadRestrictionsNone | kubectl apply -f -
```

Use the local overlay as a reference only. Override hosts, kubeconfig secret sources, image tags, and optional MCP Jungle settings for your cluster.
