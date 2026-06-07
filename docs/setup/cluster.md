# k3d Cluster Setup

These instructions create a local Kubernetes cluster for DevOpsAI development.

## Required Software

Install:

* [Docker Desktop](https://www.docker.com/products/docker-desktop/)
* [kubectl](https://kubernetes.io/docs/tasks/tools/)
* [k3d](https://k3d.io/)

Chocolatey can be used on Windows if preferred:

```powershell
choco install kubernetes-cli k3d -y
```

## Create Cluster

Delete an existing local cluster if needed:

```powershell
k3d cluster delete devops-ai
```

Create the cluster:

```powershell
k3d cluster create devops-ai `
  --servers 1 `
  --agents 2 `
  --api-port 0.0.0.0:6445 `
  --k3s-arg "--tls-san=k3d.local@server:0" `
  -p "8080:80@loadbalancer" `
  -p "8443:443@loadbalancer"
```

The `k3d.local` hostname avoids changing URLs when the local machine IP changes.

## Update Windows Hosts File

Open an elevated PowerShell:

```powershell
Start-Process powershell -Verb runAs
```

Open the hosts file:

```powershell
notepad C:\Windows\System32\drivers\etc\hosts
```

Add:

```text
127.0.0.1 k3d.local
```

## Verify Cluster Access

```powershell
kubectl cluster-info
kubectl get nodes
```

## Test Ingress with a Demo Service

```powershell
kubectl create ns devops-ai-platform
kubectl create deployment demo `
  --image=nginx `
  -n devops-ai-platform
kubectl expose deployment demo `
  --port=80 `
  --target-port=80 `
  -n devops-ai-platform
kubectl create ingress demo-ingress `
  --namespace devops-ai-platform `
  --class=traefik `
  --rule="k3d.local/=demo:80"
```

Open:

```text
http://k3d.local:8080
```

By default, k3d installs Traefik ingress. If you choose ingress-nginx later, disable Traefik when creating the cluster and update ingress classes accordingly.

## Accessing the Cluster from Another Machine

Use [remote-machine.md](remote-machine.md) for firewall and host file setup.

## Copying local docker image to k3d

```
k3d image import <image>:<tag> -c <cluster-name>
```

Update deployment `imagePullPolicy: IfNotPresent`. If it is Always then it will try to alway pull and will not consider the local image.