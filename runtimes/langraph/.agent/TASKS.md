# Tasks

## Local UI chat endpoint
* [x] Update `ui/chat` to call `/open-webui/chat` instead of `/reason`.
* [x] Send OpenWebUI-style `messages`, `thread_id`, and `conversation_id` from the UI proxy.
* [x] Keep agent URL capture/persistence through the existing localStorage-backed Agent URL field.
* [x] Allow `/open-webui/chat` calls without token/JWT when used as a local test tool.
* [x] Add tests for UI payload construction and the unauthenticated local test-tool server path.

What changed:
- The local UI test tool no longer depends on `/reason`.
- `/open-webui/chat` accepts anonymous local test-tool calls when no auth/JWT headers are present.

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
- Anonymous access is scoped to `/open-webui/chat`; `/v1/chat/completions` remains protected.

Next recommended step:
- Verify the local UI chat flow manually against a running agent URL.

## Do JWT validation based on env flag
* [x] Add `VALIDATE_OPENWEBUI_USER_JWT` to control OpenWebUI user JWT validation for chat endpoints.
* [x] When validation is false, allow missing JWT and decode unverified claims if a JWT is present.

## Pass JWT token details to tool call
* [x] Extract email id and groups from the OpenWebUI user JWT.
* [x] Pass normalized user context through `call_agent()`, LangGraph state, and sub-agent invocation.
* [x] Pass user context while loading MCP tools along with the agent id.
* [x] Create a separate DevOpsAI MCP tool JWT signed with `DEVOPSAI_TOOL_JWT_SIGNING_KEY`.
* [x] Include `agent_id`, email, groups, issuer `devopsai`, and audience `mcp-tools` in the tool JWT.

## In require_openwebui_request call a validation method
* [x] Call `validate_openwebui_user_session()` from `require_openwebui_request()`.
* [x] Keep `validate_openwebui_user_session()` as a dummy OPA-backed hook for now.

What changed:
- Chat auth is now controlled by `VALIDATE_OPENWEBUI_USER_JWT`.
- User identity is normalized and forwarded into the agent/tool path.
- MCP tools receive a distinct DevOpsAI-signed JWT instead of the OpenWebUI JWT.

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
- Dummy OPA validation must be replaced once the policy API contract is ready.
- MCP auth proxy must validate the new tool JWT claims.

Next recommended step:
- Implement the real OPA validation API call inside `validate_openwebui_user_session()`.
