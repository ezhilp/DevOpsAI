output "role_arn" {
  description = "Gateway IAM role ARN."
  value       = aws_iam_role.gateway.arn
}

output "gateway_arn" {
  description = "AgentCore Gateway ARN."
  value       = aws_bedrockagentcore_gateway.this.gateway_arn
}

output "gateway_id" {
  description = "AgentCore Gateway ID."
  value       = aws_bedrockagentcore_gateway.this.gateway_id
}

output "gateway_url" {
  description = "AgentCore Gateway URL."
  value       = aws_bedrockagentcore_gateway.this.gateway_url
}

output "policy_engine_arn" {
  description = "Policy engine ARN."
  value       = aws_bedrockagentcore_policy_engine.this.policy_engine_arn
}

output "policy_engine_id" {
  description = "Policy engine ID."
  value       = aws_bedrockagentcore_policy_engine.this.policy_engine_id
}

output "policy_engine_name" {
  description = "Policy engine name."
  value       = aws_bedrockagentcore_policy_engine.this.name
}

output "targets" {
  description = "Gateway target outputs."
  value = {
    for key, target in aws_bedrockagentcore_gateway_target.mcp : key => {
      target_id = target.target_id
    }
  }
}
