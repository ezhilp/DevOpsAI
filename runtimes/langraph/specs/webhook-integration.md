# Webhook Integration

## Endpoint

POST /webhook

## Auth

Authorization: Bearer WEBHOOK_TOKEN

## Temporary approved payload shape

The current implementation uses a dummy approval gate before calling the action sub-agent.

Required:
- One source field: `invoking_system_type`, `system_type`, or `source`
- One action text field: non-empty string `message` or `prompt`

Optional:
- `thread_id`: string
- `details`, `payload`, or `json`: extra context included in the agent prompt after approval

## Behavior

Approved payloads schedule the action sub-agent in the background and return an empty `202 Accepted`.

Rejected payloads are logged, do not call the agent, and also return an empty `202 Accepted`.
