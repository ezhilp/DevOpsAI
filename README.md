# DevOpsAI
Agentic AI to reduce DevOps effort in support

## Note
* Its a mono repo containing agents, mcps etc
* Devloped in Windows machine
* Used powershell and VS editor

## Software version
* Each modeul/sub-project is running in different platform and version. Check individual project for setup and hosting

## mcp
* Operations grouped as mcp servers based on functionality
* Deployed as pods

## General setup instructions
### Python
py -<Version> -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt

deactivate
### Running MCP servers
* Run `python -m app:server` from that MCP path

### MongoDB setup through Docker
docker run -d `
  --name mongodb `
  -p 27017:27017 `
  -v mongodb_data:/data/db `
  mongo:7

docker ps

docker exec -it mongodb mongosh
show dbs

docker stop mongodb
docker start mongodb
docker rm -f mongodb
