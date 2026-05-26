# Reads Pod, Deployment, Service, Ingress data

## Local testing
* uvicorn app.server:app
* docker compose up -d
* If connected to local cluster modify the kubeconfig file so that when running the docker container it will be able to connect to k8s from local
    * server: https://host.docker.internal:49964
    * insecure-skip-tls-verify: true
* Create Docker images to be deployed on kubernetes using kustomize
* To show test coverage for CI build `docker build --progress=plain --build-arg CACHE_BUST=$(Get-Date -Format yyyyMMddHHmmss) --target test -t k8s-read .`
* docker build -t mcp-k8s-read:v0.0.1 .