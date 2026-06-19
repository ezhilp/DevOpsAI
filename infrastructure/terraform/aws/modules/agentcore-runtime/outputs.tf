output "role_arn" {
  description = "Runtime IAM role ARN."
  value       = aws_iam_role.runtime.arn
}

output "runtime_arn" {
  description = "AgentCore runtime ARN."
  value       = aws_bedrockagentcore_agent_runtime.this.agent_runtime_arn
}

output "runtime_id" {
  description = "AgentCore runtime ID."
  value       = aws_bedrockagentcore_agent_runtime.this.agent_runtime_id
}

output "container_uri" {
  description = "Container URI passed to AgentCore runtime."
  value       = local.container_uri
}

output "ecr_repository_name" {
  description = "ECR repository name used for the runtime image."
  value       = local.ecr_repository_name
}

output "ecr_repository_arn" {
  description = "Existing ECR repository ARN used for the runtime image."
  value       = "arn:${var.partition}:ecr:${var.region}:${var.account_id}:repository/${local.ecr_repository_name}"
}

output "ecr_repository_url" {
  description = "Existing ECR repository URL used for the runtime image."
  value       = local.ecr_repository_url
}

output "image_name" {
  description = "Runtime image name."
  value       = var.image_name
}

output "image_tag" {
  description = "Runtime image tag."
  value       = var.image_tag
}
