# OpenWebUI Integration

## Required endpoints
GET /v1/models
POST /v1/chat/completions

## Auth
GET /v1/models:
- Authorization: Bearer DEVOPSAI_OPENWEBUI_KEY

POST /v1/chat/completions:
- Authorization: Bearer DEVOPSAI_OPENWEBUI_KEY
- X-DevOpsAI-User-JWT: HS256 JWT signed with DEVOPSAI_JWT_SIGNING_KEY
- User JWT validation is controlled by VALIDATE_OPENWEBUI_USER_JWT.
- DevOpsAI forwards a separate MCP tool JWT signed with DEVOPSAI_TOOL_JWT_SIGNING_KEY.

## Model name
devopsai-supervisor
