# Reads Pod, Deployment, Service, Ingress data

## Local testing
* uvicorn app.server:app
* docker build --progress=plain --build-arg CACHE_BUST=$(Get-Date -Format yyyyMMddHHmmss) --target test -t k8s-read .
* docker build -t mcp-k8s-read:v0.0.1 .
* docker run -it -v <CONFIG_FILE_LOCATION_IN_WINDOWS>:<CONFIG_FILE_LOCATION_IN_CONTAINER> k8s-read
* Example `docker run -it --rm --name k8s-read -v C:\Users\reach\.kube\config-docker:/home/appuser/.kube/config -e KUBE_CONFIG_FILE_PATH=/home/appuser/.kube/config -p 8000:8000 mcp-k8s-read:v0.0.1`
* If connected to local cluster modify the kubeconfig file so that when running the docker container it will be able to connect to k8s from local
    * server: https://host.docker.internal:49964
    * insecure-skip-tls-verify: true
