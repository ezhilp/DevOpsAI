# Instructions

## Required softwares
* Docker desktop
* choco
* k3d

## Create cluster
* k3d cluster delete devops-ai
* k3d cluster create devops-ai `
    --servers 1 `
    --agents 2 `
    --api-port 0.0.0.0:6445 `
    --k3s-arg "--tls-san=k3d.local@server:0" `
    -p "8080:80@loadbalancer" `
    -p "8443:443@loadbalancer"
* k3d.local - Instead of IP use hostname to safe guard form IP change
* By default Traefik ingress is installed. If you want to use ingress-nginx disable traefik
* Update the host file
    * Run the powershell with elevated permission `Start-Process powershell -Verb runAs`
    * `notepad C:\Windows\System32\drivers\etc\hosts`
    * Add entry `127.0.0.1 k3d.local`


## Accessing it from another machine
* Copy the config file to the new machine.
* Update the host file and add entry `<IP-ADDRESS> k3d.local`

## Test a service
* kubectl create ns devops-ai-platform
* kubectl create deployment demo `
    --image=nginx `
    -n devops-ai-platform
* kubectl expose deployment demo `
    --port=80 `
    --target-port=80 `
    -n devops-ai-platform
* kubectl create ingress demo-ingress `
  --namespace devops-ai-platform `
  --class=traefik `
  --rule="k3d.local/=demo:80"