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
