# DevOpsAI Codex Instructions

## Project goal
Build DevOpsAI: an OpenWebUI-compatible DevOps assistant using FastAPI, LangGraph, MCPJungle/MCP tools, OPA authorization, and Kubernetes read/action agents.

## Current architecture
- OpenWebUI connects to DevOpsAI through OpenAI-compatible endpoints.
- DevOpsAI Gateway exposes:
  - GET /v1/models
  - POST /v1/chat/completions
- LangGraph supervisor routes to:
  - k8s-read-agent
  - k8s-action-agent
- MCP tools are protected by auth proxy and later OPA.
- Start with shared API key authentication.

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