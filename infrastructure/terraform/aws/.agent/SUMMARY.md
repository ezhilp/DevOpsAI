# Summary

## What changed
- Validated `policy.tf` and `dev.tfvars` statically.
- Merged duplicate `environment_variables` in `dev.tfvars`.
- Updated AWS Terraform IaC so it only manages AgentCore runtimes and runtime IAM.
- Removed Registry and ECR resources from Terraform.
- Replaced the CloudFormation runtime bridge with native `aws_bedrockagentcore_agent_runtime`.
- Added optional runtime resource-based IAM policy support.
- Added a local example variable file for a public HTTP runtime using an existing ECR repository.

## Files changed
- `infrastructure/terraform/aws/versions.tf`
- `infrastructure/terraform/aws/provider.tf`
- `infrastructure/terraform/aws/variables.tf`
- `infrastructure/terraform/aws/main.tf`
- `infrastructure/terraform/aws/outputs.tf`
- `infrastructure/terraform/aws/README.md`
- `infrastructure/terraform/aws/modules/agentcore-runtime/*`
- `infrastructure/terraform/aws/examples/local/dev.tfvars`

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
- Registry and ECR repositories are intentionally external to this stack.
- Generated runtime permissions are prefix-scoped where AWS supports resource-level scoping; token, X-Ray, and metrics permissions still require broader AWS-supported scopes.

## Next recommended step
- Push the runtime image to the existing ECR repository, then run Terraform formatting and validation locally.
