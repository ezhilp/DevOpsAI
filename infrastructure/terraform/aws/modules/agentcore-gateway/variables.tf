variable "prefix" {
  description = "Resource name prefix."
  type        = string
}

variable "name" {
  description = "AgentCore Gateway name."
  type        = string

  validation {
    condition     = can(regex("^([0-9A-Za-z]-?){1,100}$", var.name))
    error_message = "name must contain only letters, numbers, and hyphens, and be at most 100 characters."
  }
}

variable "description" {
  description = "AgentCore Gateway description."
  type        = string
}

variable "authorizer_type" {
  description = "Gateway authorizer type."
  type        = string

  validation {
    condition     = contains(["NONE", "CUSTOM_JWT"], var.authorizer_type)
    error_message = "authorizer_type must be NONE or CUSTOM_JWT."
  }
}

variable "exception_level" {
  description = "Gateway exception level."
  type        = string
  default     = null
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN."
  type        = string
  default     = null
}

variable "gateway_role_policy_json" {
  description = "Optional override IAM policy JSON for the gateway role."
  type        = string
  default     = null
}

variable "policy_engine_name" {
  description = "Policy engine name."
  type        = string
}

variable "policy_engine_description" {
  description = "Policy engine description."
  type        = string
}

variable "policy_mode" {
  description = "Policy engine mode attached to the gateway."
  type        = string

  validation {
    condition     = contains(["ENFORCE", "LOG_ONLY"], var.policy_mode)
    error_message = "policy_mode must be ENFORCE or LOG_ONLY."
  }
}

variable "mcp" {
  description = "MCP protocol configuration."
  type = object({
    instructions               = optional(string)
    search_type                = optional(string)
    supported_versions         = optional(list(string), [])
    session_timeout_in_seconds = optional(number)
    enable_response_streaming  = optional(bool)
  })
}

variable "targets" {
  description = "MCP gateway targets keyed by logical target name."
  type = map(object({
    name                     = optional(string)
    description              = optional(string)
    endpoint                 = string
    listing_mode             = optional(string)
    credential_provider      = optional(string, "NONE")
    credential_service       = optional(string)
    credential_region        = optional(string)
    allowed_query_parameters = optional(list(string), [])
    allowed_request_headers  = optional(list(string), [])
    allowed_response_headers = optional(list(string), [])
  }))
  default = {}

  validation {
    condition = alltrue([
      for key, target in var.targets :
      can(regex("^([0-9A-Za-z]-?){1,100}$", coalesce(target.name, "${var.name}-${replace(key, "_", "-")}")))
    ])
    error_message = "targets[*].name must contain only letters, numbers, and hyphens, and be at most 100 characters."
  }

  validation {
    condition = alltrue([
      for target in values(var.targets) :
      startswith(target.endpoint, "https://")
    ])
    error_message = "targets[*].endpoint must start with https://."
  }

  validation {
    condition = alltrue([
      for target in values(var.targets) :
      target.credential_region == null || target.credential_service != null
    ])
    error_message = "targets[*].credential_service is required when credential_region is set."
  }

  validation {
    condition = alltrue([
      for target in values(var.targets) :
      contains(["NONE", "GATEWAY_IAM_ROLE", "CALLER_IAM", "JWT_PASSTHROUGH"], target.credential_provider)
    ])
    error_message = "targets[*].credential_provider must be NONE, GATEWAY_IAM_ROLE, CALLER_IAM, or JWT_PASSTHROUGH."
  }
}

variable "tags" {
  description = "Tags."
  type        = map(string)
}
