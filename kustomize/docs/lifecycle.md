## Credential Rotation

TODO: Define a kubeconfig credential rotation strategy to reduce the impact of credential leaks.

The rotation strategy should cover:

* How kubeconfig credentials are issued for each MCP capability.
* How credentials are rotated and revoked per cluster and per user.
* How updated kubeconfig secrets are rolled out without downtime.
* How leaked or stale kubeconfig files are detected and invalidated.
* How service accounts, client certificates, tokens, or identity-provider bindings are audited over time.

Until this is formalized, treat MCP kubeconfig secrets as sensitive credentials. Keep read, action, and admin kubeconfigs separate so one leaked credential does not grant more privilege than the affected MCP requires.
