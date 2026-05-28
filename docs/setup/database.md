# Database and Knowledge Base Setup

DevOpsAI is expected to check a knowledge base for runbooks, support notes, troubleshooting steps, environment metadata, and previous incident context.

The current local setup uses MongoDB as a simple document database option. A vector database or search index can be added later if semantic retrieval becomes required.

## Start MongoDB with Docker

```powershell
docker run -d `
  --name mongodb `
  -p 27017:27017 `
  -v mongodb_data:/data/db `
  mongo:7
```

## Check MongoDB

```powershell
docker ps
docker exec -it mongodb mongosh
```

Inside `mongosh`:

```javascript
show dbs
use devopsai
db.knowledge_base.insertOne({
  title: "Example runbook",
  source: "local",
  tags: ["example", "runbook"],
  content: "Add real DevOps support knowledge here."
})
db.knowledge_base.find()
```

## Connection String

Use this local connection string from host-based development tools:

```text
mongodb://127.0.0.1:27017/devopsai
```

From another Docker container on the same Compose network, use the MongoDB service name instead of `127.0.0.1`.

## Stop or Remove MongoDB

```powershell
docker stop mongodb
docker start mongodb
docker rm -f mongodb
```

Removing the container does not remove the `mongodb_data` volume. Remove the volume only when you intentionally want to delete local database data.

## Future Knowledge-Base Options

Future stages may add:

* Document ingestion from runbooks, wiki pages, tickets, and monitoring alerts.
* Vector search for semantic retrieval.
* Metadata filtering by application, environment, owner, cluster, namespace, or cloud provider.
