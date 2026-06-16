variable "prefix" {
  description = "Prefix used for every named resource."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z][A-Za-z0-9_-]{1,31}$", var.prefix))
    error_message = "prefix must start with a letter and contain only letters, numbers, underscores, or hyphens."
  }
}

variable "tags" {
  description = "Tags applied to all supported resources."
  type        = map(string)
  default     = {}
}

variable "runtimes" {
  description = "AgentCore runtimes keyed by logical runtime name."
  type = map(object({
    name                    = optional(string)
    description             = optional(string)
    protocol                = optional(string, "HTTP")
    image_name              = optional(string)
    image_tag               = string
    ecr_repository_name     = optional(string)
    environment_variables   = optional(map(string), {})
    managed_policy_arns     = optional(list(string), [])
    permissions_policy_json = optional(string)
    network = object({
      mode = optional(string, "PUBLIC")
      vpc_config = optional(object({
        security_group_ids = list(string)
        subnet_ids         = list(string)
      }))
    })
    lifecycle = optional(object({
      idle_runtime_session_timeout = optional(number, 900)
      max_lifetime                 = optional(number, 3600)
    }), {})
    request_header_allowlist = optional(list(string), [])
    resource_policy = optional(object({
      enabled                = optional(bool, false)
      allowed_principal_arns = optional(list(string), [])
      actions = optional(list(string), [
        "bedrock-agentcore:InvokeAgentRuntime"
      ])
      source_vpc_ids  = optional(list(string), [])
      source_vpce_ids = optional(list(string), [])
      policy_json     = optional(string)
    }), {})
    tags = optional(map(string), {})
  }))
  default = {}
}
