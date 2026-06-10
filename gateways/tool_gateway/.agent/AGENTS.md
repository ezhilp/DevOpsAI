# DevOpsAI Codex Instructions

## Project goal
Gateway layer with OPA to authorize agent to invoke tools by logged in user and user group

## Current architecture
- Tool gateway expose tool method along with expecting headers in the request containg a JWT token with
      "sub": context["sub"],
      "email": context["email"],
      "groups": context["groups"],
      "name": context.get("name"),
      "role": context.get("role"),
      "agent_id": agent_id,
      "iss": "devopsai",
      "aud": "mcp-tools",
      "iat": now,
      "exp": now + DEVOPSAI_TOOL_JWT_TTL_SECONDS,
- Decode the JWT token and get user, group, role and agent id
- Call OPA with user, group, role and agent id
- OPA rule engine will validate and send whether it is authorized

## Coding rules
- Use Python 3.12.
- Use FastAPI.
- Keep endpoints small.
- Put business logic in services.
- Do not hardcode secrets.
- Use .env for local values.
- Add or update tests for every functionality.
- Prefer typed functions: dict[str, Any], list[str].
- Keep destructive Kubernetes actions behind explicit approval.

## Required after every change
Update:
1. docs/CONTEXT.md
2. docs/TASKS.md
3. notes/changelog-context.md

Each update must include:
- What changed
- Files changed
- How to run/test
- Pending issues
- Next recommended step

## Before coding
Read:
- docs/ARCHITECTURE.md
- docs/CONTEXT.md
- docs/TASKS.md
- relevant file under specs/

## Do not do
- Do not rewrite unrelated files.
- Do not change API contracts without updating specs.
- Do not bypass authentication.
- Do not add destructive MCP tools without approval logic.