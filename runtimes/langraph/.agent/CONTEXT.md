# Context

## 2026-06-06 - Local chat UI uses open-webui chat endpoint

What changed:
- Updated the local `ui/chat` test tool to call `/open-webui/chat` instead of the removed `/reason` endpoint.
- Changed the test UI proxy payload to send OpenWebUI-style `messages`, `thread_id`, and `conversation_id`.
- Preserved the existing browser `localStorage` agent URL behavior in the UI and documented it.
- Added an unauthenticated local test-tool path for `POST /open-webui/chat` when no auth or user JWT headers are present.
- Authenticated OpenWebUI calls still use `require_openwebui_request()` when auth/JWT headers are supplied.
- Added tests for the UI payload builder and anonymous local test-tool server path.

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
- LangGraph tests: `python -m pytest`
- UI tests: `cd ../../ui/chat; python -m unittest discover -s tests`
- UI compile sanity: `cd ../../ui/chat; python -m compileall app.py tests`
- Run agent: `python -m uvicorn app.server:app --reload`
- Run UI: `cd ../../ui/chat; python app.py`

Pending issues:
- `/open-webui/chat` now allows anonymous calls only when no auth/JWT headers are supplied; this is intended for the local test UI, not the production OpenAI-compatible `/v1/chat/completions` path.

Next recommended step:
- Start the local UI, save the agent URL in the sidebar, and confirm chats reach `/open-webui/chat`.

## 2026-06-06 - Env-gated user JWT and MCP tool JWT propagation

What changed:
- Added `VALIDATE_OPENWEBUI_USER_JWT` to control whether OpenWebUI user JWTs are signature/audience/issuer validated on chat endpoints.
- Added `require_openwebui_request()` in auth as the shared OpenWebUI policy path: service bearer auth, optional/required user JWT handling, normalized user context, and dummy OPA-style session validation.
- Added normalized user context extraction for `email`, `groups`, `sub`, `name`, and `role`.
- Passed user context from `POST /open-webui/chat` and `POST /v1/chat/completions` into `call_agent()`, LangGraph state, reasoning/action nodes, and MCP tool loading.
- Added separate MCP tool JWT creation with `DEVOPSAI_TOOL_JWT_SIGNING_KEY`; tool JWTs use issuer `devopsai`, audience `mcp-tools`, include `agent_id`, and are distinct from the OpenWebUI JWT.
- Changed MCP tool headers to always use the generated tool JWT instead of static per-agent bearer tokens.
- Added `DEVOPSAI_TOOL_JWT_SIGNING_KEY`, `DEVOPSAI_TOOL_JWT_TTL_SECONDS`, and `VALIDATE_OPENWEBUI_USER_JWT` to `.env`, Docker Compose, docs, and spec.
- Removed warning-level prompt/response logs from `openai_chat_completions`.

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
- Install dependencies: `python -m pip install -r requirements.txt`
- Validate dependencies: `python -m pip check`
- Run tests: `python -m pytest`
- Compile sanity check: `python -m compileall app tests`
- Validate agent compose: `docker compose --env-file .env config --quiet`
- Validate OpenWebUI compose: `cd ../../ai_hosting; docker compose --env-file ../agents/langraph/.env config --quiet`
- Run the API locally: `python -m uvicorn app.server:app --reload`

Pending issues:
- `validate_openwebui_user_session()` is intentionally a dummy hook until the real OPA API contract is available.
- MCP auth proxy must validate the new `devopsai`/`mcp-tools` JWT contract for downstream authorization.

Next recommended step:
- Replace the dummy session validation method with the OPA-backed API call and add contract tests for allowed/denied decisions.

## 2026-06-06 - OpenWebUI model discovery fix

What changed:
- Changed `GET /v1/models` back to service-token-only auth so OpenWebUI model discovery can succeed without a per-user JWT.
- Kept `X-DevOpsAI-User-JWT` validation on chat endpoints where user context is available and required.
- Aligned the advertised model id and default chat model with `specs/openwebui-integration.md`: `devopsai-supervisor`.
- Enabled the OpenAI-compatible provider in `ai_hosting/docker-compose.yaml` and mapped `OPENAI_API_KEY` from `OPEN_WEBUI_API_KEY` so OpenWebUI can call `/v1/models`.
- Updated `ai_hosting/open_webui.py` to use the canonical `devopsai-supervisor` pipe id/model and declare its Python requirements.
- Updated tests for service-token-only model discovery.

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
- Install dependencies: `python -m pip install -r requirements.txt`
- Run tests: `python -m pytest`
- Validate agent compose: `docker compose --env-file .env config`
- Validate OpenWebUI compose: `cd ../../ai_hosting; docker compose --env-file ../agents/langraph/.env config`
- Restart services: `docker compose --env-file .env up -d --build` from `agents/langraph`, then `docker compose --env-file ../agents/langraph/.env up -d open-webui` from `ai_hosting`.

Pending issues:
- OpenWebUI Pipe Functions are installed/enabled through OpenWebUI's Functions workspace. The local `ai_hosting/open_webui.py` file is prepared for import, but Compose alone does not register it as an enabled function.
- Direct OpenAI-compatible model discovery lists `devopsai-supervisor`; per-user JWT forwarding for chat still requires the DevOpsAI Pipe function path.

Next recommended step:
- Import or update `ai_hosting/open_webui.py` in OpenWebUI Workspace > Functions, enable it, and confirm `DevOpsAI` appears as an external/pipe model.

## 2026-06-06 - OpenWebUI user JWT validation

What changed:
- Fixed `app/auth/security.py` imports and config usage for OpenWebUI user JWT decoding.
- Added `require_openwebui_request()` in `app/server.py` to validate both the service bearer token and `X-DevOpsAI-User-JWT`.
- Applied user-JWT validation to `POST /v1/chat/completions` and `POST /open-webui/chat`.
- Added `DEVOPSAI_JWT_SIGNING_KEY` to config re-exports and Docker Compose environment values.
- Added `KUBE_CONFIG_FILE_PATH` and `MONGO_URI` to Docker Compose because they are present in `.env`.
- Added direct `PyJWT` dependency because the app imports `jwt` directly.
- Updated the OpenWebUI integration spec to document the user JWT header.
- Added tests for JWT decode behavior and OpenWebUI/OpenAI endpoint auth wiring.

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
- Install dependencies: `python -m pip install -r requirements.txt`
- Validate dependencies: `python -m pip check`
- Run tests: `python -m pytest`
- Compile sanity check: `python -m compileall app tests`
- Validate compose: `docker compose config`
- Run the API locally: `python -m uvicorn app.server:app --reload`

Pending issues:
- OpenWebUI model discovery was later changed to service-token-only because model listing may occur before a user JWT is available.
- OpenWebUI model id mismatch remains outside this auth change.

Next recommended step:
- Run the OpenWebUI pipe end-to-end and confirm it forwards `Authorization` plus `X-DevOpsAI-User-JWT` to `/v1/chat/completions`.

## 2026-06-06 - Read-only pod details tool-call fix

What changed:
- Added deterministic supervisor routing for obvious Kubernetes read requests so prompts like `get details of pod mcp-jungle-5f86f94c47-28wtl from ns devops-ai-platform from cluster local` route to the reasoning/read agent without relying on the supervisor LLM.
- Kept deterministic action routing ahead of read routing so mutating prompts such as `delete pod ...` still route to the action agent.
- Strengthened the reasoning system prompt to require calling matching read-only tools before answering resource get/describe/list/status/detail requests.
- Added a required reasoning prompt suffix so custom `.env` `REASONING_SYSTEM_PROMPT` values cannot remove the tool-call requirement.
- Added fail-fast checks when reasoning or action agents initialize with zero MCP tools.
- Added tests for deterministic read/action routing and prompt override behavior.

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
- Install dependencies: `python -m pip install -r requirements.txt`
- Validate dependencies: `python -m pip check`
- Run tests: `python -m pytest`
- Compile sanity check: `python -m compileall app tests`
- Run the API locally: `python -m uvicorn app.server:app --reload`

Pending issues:
- This change prevents obvious read prompts from drifting into the action/admin route and strengthens tool-use instructions, but live tool execution still depends on the MCP read server exposing a suitable pod get/describe tool.
- Existing OpenWebUI model id mismatch remains outside this fix.

Next recommended step:
- Run the reported pod-details prompt against a live MCP read server and verify the final answer contains tool-returned pod fields rather than sample commands.

## 2026-06-06 - Tool factory and rearranged import validation

What changed:
- Normalized rearranged package imports to use the runnable `app.*` package path instead of `agents.langraph.app.*`.
- Added `app/factory/tool_factory.py` to centralize MCP `MultiServerMCPClient` construction/loading, matching the existing `llm_factory` pattern.
- Kept `app/tools/tools.py` focused on agent tool routing, MCP headers, and reasoning/action server definitions.
- Added package initializers for `app/factory/`, `app/tools/`, and `app/webhook/`.
- Removed the stale `app.message_parsing` import from `app/server.py`; the local message parser remains in the endpoint module.
- Added tests for MCP tool factory construction, action server wiring, and default/action tool routing.
- Validated dependencies with `python -m pip check`.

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
- Install dependencies: `python -m pip install -r requirements.txt`
- Validate dependencies: `python -m pip check`
- Run tests: `python -m pytest`
- Compile sanity check: `python -m compileall app tests`
- Run the API locally: `python -m uvicorn app.server:app --reload`

Pending issues:
- The OpenWebUI spec still names model `devopsai-supervisor`, while the current endpoint returns `devops-ai-k8s-agent`; this was left unchanged because the task was import/factory validation.
- The application has no dedicated dev/test requirements file, so pytest remains in `requirements.txt`.

Next recommended step:
- Decide whether to align the OpenWebUI model id with `specs/openwebui-integration.md` or update the spec to match the current endpoint response.

## 2026-06-06 - Config and auth package refactor

What changed:
- Split the former monolithic `app/config.py` into the `app/config/` package with separate modules for environment loading, LLM settings, prompts, runtime/LangGraph config, MCP settings, and API auth token settings.
- Moved bearer-token helpers from `app/auth.py` into the dedicated `app/auth/` package.
- Kept existing public imports such as `from app.config import LLM_PROVIDER` and `from app.auth import require_configured_token` working through package re-exports.
- Added focused tests for config/env prompt handling, runtime metadata config, MCP agent-token lookup, and auth validation.
- Added `pytest` to `requirements.txt` because the repo already contains pytest tests and now documents the runner as an installable dependency.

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
- Install dependencies: `python -m pip install -r requirements.txt`
- Run tests: `python -m pytest`
- Run the API locally: `python -m uvicorn app.server:app --reload`

Pending issues:
- The task wording also mentions grouping more files under directories. This change completed the requested config and auth separation while leaving existing endpoint modules `server.py` and `app.py` in place and avoiding broader unrelated module moves.
- OpenWebUI spec still names model `devopsai-supervisor`, while the current endpoint returns `devops-ai-k8s-agent`; this pre-existing contract mismatch was not changed in this refactor.

Next recommended step:
- Decide whether the remaining flat modules under `app/` should be moved into additional packages such as `services/` or `api/`, and update imports/specs in a separate focused change.
