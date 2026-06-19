# DevOpsAI AWS Terraform

Terraform for reusable AWS IaC that provisions:

- AgentCore Runtime IAM roles, least-scoped runtime policies, and native Terraform-managed runtimes.
- Optional AgentCore resource-based IAM policies for runtime invocation access.
- AgentCore MCP Gateways, policy engines, and MCP server targets.

Registry records and ECR repositories are intentionally not created here. Create
or update them separately before applying this runtime stack.

Agent Registry resources are not currently created by this Terraform stack. If a
runtime needs `AGENT_REGISTRY_IDS`, pass it through that runtime's
`environment_variables` map from CI or another stack output.

## Local State

This stack intentionally uses Terraform local state. No S3 backend or DynamoDB lock table is configured.

## Run

```powershell
terraform init
terraform fmt -recursive
terraform validate
terraform plan -var-file examples/dev.tfvars
```

The AWS provider is configured for `us-east-1` in `provider.tf`.

## Naming And Tags

`prefix` is applied uniformly to generated physical names:

- runtimes: `<prefix>_<runtime name-or-key>`
- MCP gateways: `<prefix>-<gateway name-or-key>`
- MCP gateway targets: `<prefix>-<gateway name-or-key>-<target name-or-key>`
- policy engines: `<prefix>_<policy engine name-or-default>`

The optional `name` fields are treated as suffixes. For example, with
`prefix = "devopsai"` and gateway `name = "k8s-gateway"`, Terraform creates
`devopsai-k8s-gateway`.

All taggable resources receive the root `tags`, `Project = prefix`, and a
resource-specific `Name` tag.

## Runtime Images

Each runtime references an existing ECR image. By default, the image URI is
derived as:

```text
<account-id>.dkr.ecr.us-east-1.amazonaws.com/<image-name-with-hyphens>:<image_tag>
```

Set `ecr_repository_name` on a runtime to override the ECR repository name.
Set `image_name` to override the default image/repository base name. If
`image_tag` is omitted, it defaults to `latest`.

AgentCore runtime creation fails if the referenced image does not exist yet.
Create the ECR repository and push the image before applying this stack. The
`runtime_images` output shows the exact repository, image name, tag, and URI used
by each runtime.

## MCP Gateways

Set `mcp_gateways` to create one or more MCP gateways. Gateways are independent
from runtimes; one gateway can serve multiple agents and can contain multiple
targets.

Each gateway creates:

- an IAM role for AgentCore Gateway
- a policy engine
- zero or more MCP server targets

Gateway URLs are returned in the `mcp_gateways` output. Use the relevant
`gateway_url` as `MCP_SERVER_URL` for leaf agent runtimes.

For a local MCP server, create a temporary public HTTPS endpoint before setting
`mcp_gateways[*].targets[*].endpoint`:

```powershell
cloudflared tunnel --url http://localhost:<PORT>
```

Use the generated URL with the MCP path, for example:

```hcl
endpoint = "https://<generated-subdomain>.trycloudflare.com/mcp"
```

This stack does not create Cedar policies. Use the `policy_update_inputs` output
from CI or a separate deployment step to create or update policies after the
runtime, gateway, and policy engine ARNs are known.
