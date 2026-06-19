variable "prefix" {
  description = "Resource name prefix."
  type        = string
}

variable "name" {
  description = "AgentCore runtime name."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z][A-Za-z0-9_]{0,47}$", var.name))
    error_message = "name must start with a letter, use letters/numbers/underscores, and be at most 48 characters."
  }
}

variable "description" {
  description = "AgentCore runtime description."
  type        = string
}

variable "region" {
  description = "AWS region."
  type        = string
}

variable "account_id" {
  description = "AWS account ID."
  type        = string
}

variable "partition" {
  description = "AWS partition."
  type        = string
}

variable "protocol" {
  description = "AgentCore runtime protocol."
  type        = string

  validation {
    condition     = contains(["HTTP", "MCP", "A2A", "AGUI"], var.protocol)
    error_message = "protocol must be one of HTTP, MCP, A2A, or AGUI."
  }
}

variable "image_name" {
  description = "Container image name used for environment metadata and the default ECR repository name."
  type        = string
}

variable "image_tag" {
  description = "Container image tag."
  type        = string
}

variable "ecr_repository_name" {
  description = "Optional ECR repository name override. Defaults to image_name with underscores converted to hyphens."
  type        = string
  default     = null
}

variable "environment_variables" {
  description = "Runtime environment variables."
  type        = map(string)
}

variable "managed_policy_arns" {
  description = "Managed policies to attach to the runtime role."
  type        = list(string)
}

variable "permissions_policy_json" {
  description = "Optional override IAM policy JSON for the runtime role."
  type        = string
  default     = null
}

variable "network" {
  description = "Runtime network configuration."
  type = object({
    mode = optional(string, "PUBLIC")
    vpc_config = optional(object({
      security_group_ids = list(string)
      subnet_ids         = list(string)
    }))
  })

  validation {
    condition     = contains(["PUBLIC", "VPC"], var.network.mode)
    error_message = "network.mode must be PUBLIC or VPC."
  }

  validation {
    condition     = var.network.mode != "VPC" || var.network.vpc_config != null
    error_message = "network.vpc_config is required when network.mode is VPC."
  }
}

variable "runtime_lifecycle" {
  description = "Runtime lifecycle configuration."
  type = object({
    idle_runtime_session_timeout = optional(number, 900)
    max_lifetime                 = optional(number, 3600)
  })
}

variable "request_header_allowlist" {
  description = "HTTP request headers passed through to the runtime."
  type        = list(string)
}

variable "resource_policy" {
  description = "Optional IAM-style resource policy for invoking or managing the runtime."
  type = object({
    enabled                = optional(bool, false)
    allowed_principal_arns = optional(list(string), [])
    actions = optional(list(string), [
      "bedrock-agentcore:InvokeAgentRuntime"
    ])
    source_vpc_ids  = optional(list(string), [])
    source_vpce_ids = optional(list(string), [])
    policy_json     = optional(string)
  })
  default = {}

  validation {
    condition = (
      !try(var.resource_policy.enabled, false) ||
      try(var.resource_policy.policy_json, null) != null ||
      length(try(var.resource_policy.allowed_principal_arns, [])) > 0
    )
    error_message = "resource_policy.allowed_principal_arns must be set when resource_policy.enabled is true and policy_json is not provided."
  }
}

variable "tags" {
  description = "Tags."
  type        = map(string)
}
