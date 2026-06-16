# DevOpsAI AWS Terraform

Terraform for reusable AWS IaC that provisions:

- AgentCore Runtime IAM roles, least-scoped runtime policies, and native Terraform-managed runtimes.
- Optional AgentCore resource-based IAM policies for runtime invocation access.

Registry and ECR repositories are intentionally not created here. Create them manually or in a separate stack before applying this runtime stack.

## Local State

This stack intentionally uses Terraform local state. No S3 backend or DynamoDB lock table is configured.

## Run

```powershell
terraform init
terraform fmt -recursive
terraform validate
terraform plan -var-file examples/local/dev.tfvars
```

The AWS provider is configured for `us-east-1` in `provider.tf`.

By default, each runtime image URI is derived as:

```text
<account-id>.dkr.ecr.us-east-1.amazonaws.com/<runtime-name-with-hyphens>:<image_tag>
```

Set `ecr_repository_name` on a runtime to override the ECR repository name.
