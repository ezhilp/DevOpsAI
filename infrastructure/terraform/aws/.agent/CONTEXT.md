# Context

## What changed
- Validated `examples/local/dev.tfvars` and `modules/agentcore-runtime/policy.tf` by static inspection.
- Fixed duplicate `environment_variables` in `dev.tfvars` so `AGENT_REGISTRY_IDS` and `LOG_LEVEL` are both preserved.
- Removed AgentCore Registry and ECR creation from this stack.
- Switched AgentCore Runtime from CloudFormation to the native `aws_bedrockagentcore_agent_runtime` Terraform resource.
- Added `provider.tf` with the AWS provider fixed to `us-east-1`.
- Runtime image URI is now derived from account ID, region, runtime name, and `image_tag`; `ecr_repository_name` can override the repository name.
- Added optional `aws_bedrockagentcore_resource_policy` support for IAM-style runtime access.

## Files changed
- `versions.tf`
- `provider.tf`
- `variables.tf`
- `main.tf`
- `outputs.tf`
- `README.md`
- `modules/agentcore-runtime/*`
- `examples/local/dev.tfvars`
- `.agent/CONTEXT.md`
- `.agent/SUMMARY.md`
- `notes/changelog-context.md`

## How to run/test
```powershell
cd infrastructure/terraform/aws
terraform init
terraform fmt -recursive
terraform validate
terraform plan -var-file examples/local/dev.tfvars
```

## Pending issues
- Terraform/OpenTofu/TFLint are not installed in this environment, so tool-native validation was not run.
- Registry and ECR repositories must be created manually or by a separate stack.
- Runtime images must be built and pushed to ECR before applying a runtime that references the image tag.
- Private runtime networking requires valid subnet and security group IDs.

## Next recommended step
- Create/push the ECR image, then run `terraform init`, `terraform fmt -recursive`, and `terraform validate`.
