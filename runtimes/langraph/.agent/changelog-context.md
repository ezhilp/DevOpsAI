# Changelog Context

## 2026-06-06 - Local chat UI uses open-webui chat endpoint

What changed:
- Updated `ui/chat` to proxy chat requests to `/open-webui/chat`.
- Added `build_chat_payload()` to construct `messages`, `thread_id`, and `conversation_id`.
- Kept Agent URL capture/preservation in the existing localStorage-backed sidebar field.
- Added an anonymous local test-tool context for `/open-webui/chat` when no auth/JWT headers are present.
- Added tests for UI payload construction and server behavior.

Files changed:
- `app/server.py`
- `tests/test_server_openwebui_auth.py`
- `../../ui/chat/app.py`
- `../../ui/chat/README.md`
- `../../ui/chat/tests/test_app.py`
- `docs/CONTEXT.md`
- `docs/TASKS.md`
- `notes/changelog-context.md`

How to run/test:
- `python -m pytest`
- `cd ../../ui/chat; python -m unittest discover -s tests`
- `cd ../../ui/chat; python -m compileall app.py tests`
- `python -m uvicorn app.server:app --reload`
- `cd ../../ui/chat; python app.py`

Pending issues:
- Manual browser verification is still needed against a running agent service.

Next recommended step:
- Use the UI Agent URL field to point at the running agent and send a chat prompt.

## 2026-06-06 - Env-gated user JWT and MCP tool JWT propagation

What changed:
- Added `VALIDATE_OPENWEBUI_USER_JWT` for chat endpoint user-JWT validation.
- Added normalized OpenWebUI user context extraction for email, groups, subject, name, and role.
- Added dummy `validate_openwebui_user_session()` OPA hook and called it from `require_openwebui_request()`.
- Passed user context through `call_agent()`, LangGraph state, reasoning/action nodes, and MCP tool loading.
- Added `create_tool_auth_jwt()` for a distinct DevOpsAI-signed MCP tool JWT with `agent_id`, email, and groups.
- Updated MCP headers to use the generated tool JWT.
- Added `DEVOPSAI_TOOL_JWT_SIGNING_KEY` and `DEVOPSAI_TOOL_JWT_TTL_SECONDS` env/config/compose/spec docs.
- Removed warning-level prompt/response logs from OpenAI-compatible chat.

Files changed:
- `app/auth/security.py`
- `app/auth/__init__.py`
- `app/config/api.py`
- `app/config/mcp.py`
- `app/config/__init__.py`
- `app/server.py`
- `app/app.py`
- `app/agents/state.py`
- `app/agents/reasoning_agent.py`
- `app/agents/action_agent.py`
- `app/tools/tools.py`
- `.env`
- `docker-compose.yaml`
- `specs/openwebui-integration.md`
- `README.md`
- `tests/test_config_refactor.py`
- `tests/test_server_openwebui_auth.py`
- `tests/test_tool_factory.py`
- `docs/CONTEXT.md`
- `docs/TASKS.md`
- `notes/changelog-context.md`

How to run/test:
- `python -m pip install -r requirements.txt`
- `python -m pip check`
- `python -m pytest`
- `python -m compileall app tests`
- `docker compose --env-file .env config --quiet`
- `cd ../../ai_hosting; docker compose --env-file ../agents/langraph/.env config --quiet`
- `python -m uvicorn app.server:app --reload`

Pending issues:
- Dummy OPA validation needs replacement with the real authorization API.
- MCP auth proxy needs to enforce the `devopsai`/`mcp-tools` token claims.

Next recommended step:
- Add OPA integration tests once the validation API contract is defined.

## 2026-06-06 - OpenWebUI model discovery fix

What changed:
- Relaxed `GET /v1/models` to require only `Authorization: Bearer <OPEN_WEBUI_API_KEY>`.
- Kept user JWT validation on chat endpoints.
- Changed the advertised/default model id to `devopsai-supervisor`.
- Enabled the OpenAI-compatible provider in `ai_hosting/docker-compose.yaml` and set `OPENAI_API_KEY` from `OPEN_WEBUI_API_KEY`.
- Updated the DevOpsAI Pipe function to use `devopsai-supervisor` and declare `httpx, PyJWT` requirements.
- Updated tests for model discovery auth.

Files changed:
- `app/server.py`
- `specs/openwebui-integration.md`
- `README.md`
- `tests/test_server_openwebui_auth.py`
- `../../ai_hosting/docker-compose.yaml`
- `../../ai_hosting/open_webui.py`
- `docs/CONTEXT.md`
- `docs/TASKS.md`
- `notes/changelog-context.md`

How to run/test:
- `python -m pip install -r requirements.txt`
- `python -m pytest`
- `docker compose --env-file .env config`
- `cd ../../ai_hosting; docker compose --env-file ../agents/langraph/.env config`

Pending issues:
- Compose can make OpenWebUI discover the OpenAI-compatible model, but the JWT Pipe still must be installed/enabled in OpenWebUI Functions for per-user JWT chat.

Next recommended step:
- Restart OpenWebUI and the LangGraph agent, then import/enable `ai_hosting/open_webui.py` in OpenWebUI Functions if the pipe model is not visible.

## 2026-06-06 - OpenWebUI user JWT validation

What changed:
- Fixed `decode_openwebui_user_jwt()` by importing `jwt`, `Any`, and `DEVOPSAI_JWT_SIGNING_KEY`.
- Added shared OpenWebUI request validation in `app/server.py`.
- Validated `X-DevOpsAI-User-JWT` for chat endpoints.
- Added Docker Compose mappings for `DEVOPSAI_JWT_SIGNING_KEY`, `KUBE_CONFIG_FILE_PATH`, and `MONGO_URI`.
- Added direct `PyJWT==2.13.0` dependency.
- Updated OpenWebUI spec to document the user JWT header.
- Added JWT decoder and endpoint auth tests.

Files changed:
- `app/auth/security.py`
- `app/auth/__init__.py`
- `app/config/__init__.py`
- `app/server.py`
- `docker-compose.yaml`
- `requirements.txt`
- `specs/openwebui-integration.md`
- `tests/test_config_refactor.py`
- `tests/test_server_openwebui_auth.py`
- `docs/CONTEXT.md`
- `docs/TASKS.md`
- `notes/changelog-context.md`

How to run/test:
- `python -m pip install -r requirements.txt`
- `python -m pip check`
- `python -m pytest`
- `python -m compileall app tests`
- `docker compose config`
- `python -m uvicorn app.server:app --reload`

Pending issues:
- `GET /v1/models` was later relaxed to service-token-only auth.
- OpenWebUI model id mismatch was later resolved.

Next recommended step:
- Confirm OpenWebUI pipe requests include both `Authorization` and `X-DevOpsAI-User-JWT` in the deployed environment.

## 2026-06-06 - Read-only pod details tool-call fix

What changed:
- Added deterministic supervisor routing for obvious Kubernetes read requests before the supervisor LLM is called.
- Strengthened the reasoning prompt so get/describe/list/status/detail requests must call read-only tools before answering.
- Appended the required reasoning tool-use instruction even when `.env` overrides `REASONING_SYSTEM_PROMPT`.
- Added fail-fast errors when reasoning/action agents initialize with no MCP tools.
- Added tests for the reported pod-details routing case, action precedence, supervisor fallback, and prompt override behavior.

Files changed:
- `app/agents/supervisor_agent.py`
- `app/agents/reasoning_agent.py`
- `app/agents/action_agent.py`
- `app/config/prompts.py`
- `tests/test_supervisor_routing.py`
- `tests/test_config_refactor.py`
- `docs/CONTEXT.md`
- `docs/TASKS.md`
- `notes/changelog-context.md`

How to run/test:
- `python -m pip install -r requirements.txt`
- `python -m pip check`
- `python -m pytest`
- `python -m compileall app tests`
- `python -m uvicorn app.server:app --reload`

Pending issues:
- End-to-end confirmation depends on a reachable MCP read server and available pod read tools.
- OpenWebUI model id mismatch is still pending.

Next recommended step:
- Re-run the original pod details prompt with live MCP services and verify the response is based on returned pod data, not tool command examples.

## 2026-06-06 - Tool factory and rearranged import validation

What changed:
- Normalized imports after the file rearrangement so modules use `app.*` package paths.
- Added `app/factory/tool_factory.py` to construct/load MCP tool clients in the same factory style as `llm_factory`.
- Added `__init__.py` package re-exports for `app/factory/`, `app/tools/`, and `app/webhook/`.
- Kept `app/tools/tools.py` as the tool routing/header layer.
- Added tests for tool factory loading, action MCP server wiring, and reasoning/action routing.
- Validated installed dependency compatibility with `python -m pip check`.

Files changed:
- `app/factory/tool_factory.py`
- `app/factory/__init__.py`
- `app/tools/tools.py`
- `app/tools/__init__.py`
- `app/webhook/__init__.py`
- `app/factory/llm_factory.py`
- `app/agents/action_agent.py`
- `app/agents/reasoning_agent.py`
- `app/agents/supervisor_agent.py`
- `app/agents/graph.py`
- `app/app.py`
- `app/server.py`
- `app/webhook/webhook.py`
- `tests/test_tool_factory.py`
- `tests/test_webhook_helpers.py`
- `docs/CONTEXT.md`
- `docs/TASKS.md`
- `notes/changelog-context.md`

How to run/test:
- `python -m pip install -r requirements.txt`
- `python -m pip check`
- `python -m pytest`
- `python -m compileall app tests`
- `python -m uvicorn app.server:app --reload`

Pending issues:
- OpenWebUI model name mismatch remains: spec says `devopsai-supervisor`, endpoint currently returns `devops-ai-k8s-agent`.
- Test-only dependencies are still in the single requirements file.

Next recommended step:
- Resolve the OpenWebUI model id mismatch in a focused API-contract change.

## 2026-06-06 - Config and auth package refactor

What changed:
- Split config concerns into `app/config/` modules for env loading, LLM provider settings, prompts, runtime config, MCP config, and API tokens.
- Moved authentication helpers into `app/auth/security.py`.
- Preserved existing import compatibility through `app/config/__init__.py` and `app/auth/__init__.py`.
- Added tests covering config override behavior, runtime metadata config, MCP agent-token lookup, and auth validation.
- Added `pytest==8.4.1` to `requirements.txt`.

Files changed:
- `app/config/env.py`
- `app/config/llm.py`
- `app/config/prompts.py`
- `app/config/runtime.py`
- `app/config/mcp.py`
- `app/config/api.py`
- `app/config/__init__.py`
- `app/auth/security.py`
- `app/auth/__init__.py`
- `app/config.py` removed
- `app/auth.py` removed
- `tests/test_config_refactor.py`
- `requirements.txt`
- `docs/CONTEXT.md`
- `docs/TASKS.md`
- `notes/changelog-context.md`

How to run/test:
- `python -m pip install -r requirements.txt`
- `python -m pytest`
- `python -m uvicorn app.server:app --reload`

Pending issues:
- Further grouping of flat `app/` modules was not included to keep this refactor scoped.
- OpenWebUI spec model name and server response model id still differ from each other.

Next recommended step:
- Confirm the desired package layout for remaining modules before moving endpoint-adjacent files.
