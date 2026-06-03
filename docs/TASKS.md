# Tasks

## 2026-06-03 - LangGraph webhook validation gate

What changed:
- Added validation before webhook action execution.
- Logged malformed webhook payloads and skipped agent invocation.
- Added tests for approved and rejected webhook payloads.

Files changed:
- `agents/langraph/app/server.py`
- `agents/langraph/tests/test_server_webhook.py`
- `agents/langraph/README.md`
- `agents/langraph/specs/webhook-integration.md`
- `docs/CONTEXT.md`
- `docs/TASKS.md`
- `notes/changelog-context.md`

How to run/test:
- `cd agents/langraph`
- `docker build --target test -t k8s-reasoning-agent:test --build-arg CACHE_BUST=webhook-validation .`

Pending issues:
- The validator is intentionally a dummy implementation.
- No OPA or source-specific approval policy is wired yet.

Next recommended step:
- Add a formal webhook schema and map approved action types to policy decisions.

## 2026-06-03 - LangGraph server helper module split

What changed:
- Kept `app/server.py` focused on FastAPI routes.
- Moved auth, message parsing, and webhook helper functions into separate modules.
- Added direct tests for webhook helper behavior.

Files changed:
- `agents/langraph/app/server.py`
- `agents/langraph/app/auth.py`
- `agents/langraph/app/message_parsing.py`
- `agents/langraph/app/webhook.py`
- `agents/langraph/tests/test_webhook_helpers.py`

How to run/test:
- `cd agents/langraph`
- `docker build --target test -t k8s-reasoning-agent:test --build-arg CACHE_BUST=server-helper-split .`

Pending issues:
- No production-grade webhook schema or OPA authorization is wired yet.

Next recommended step:
- Add formal webhook schemas and expand helper tests around the final approved payload contract.
