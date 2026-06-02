# MCP_JUNGLE is used host all the tools
* Run the docker commands to bring the mcp_jungle service up.
    ```
    docker compose up -d
    docker compose -f docker-compose.yaml up -d --build
    docker compose stop
    ```
* GUI available at localhost:8080
* MCP server available at localhost:8080/mcp
* Modify the port if needed

# TODO
Codify tool groups creation

