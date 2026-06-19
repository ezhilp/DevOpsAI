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
    image_tag               = optional(string, "latest")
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

  validation {
    condition = alltrue([
      for key, runtime in var.runtimes :
      can(regex("^[A-Za-z][A-Za-z0-9_]{0,47}$", "${replace(var.prefix, "-", "_")}_${replace(coalesce(runtime.name, key), "-", "_")}"))
    ])
    error_message = "Runtime physical names are built as <prefix>_<name-or-key> and must start with a letter, use letters/numbers/underscores, and be at most 48 characters."
  }
}

variable "mcp_gateways" {
  description = "AgentCore MCP gateways keyed by logical gateway name. A gateway can serve many agent runtimes and can have multiple MCP targets."
  type = map(object({
    name                      = optional(string)
    description               = optional(string)
    authorizer_type           = optional(string, "NONE")
    exception_level           = optional(string)
    kms_key_arn               = optional(string)
    gateway_role_policy_json  = optional(string)
    policy_engine_name        = optional(string)
    policy_engine_description = optional(string)
    policy_mode               = optional(string, "ENFORCE")
    mcp = optional(object({
      instructions               = optional(string)
      search_type                = optional(string)
      supported_versions         = optional(list(string), [])
      session_timeout_in_seconds = optional(number)
      enable_response_streaming  = optional(bool)
    }), {})
    targets = optional(map(object({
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
    })), {})
    tags = optional(map(string), {})
  }))
  default = {}

  validation {
    condition = alltrue([
      for gateway in values(var.mcp_gateways) :
      contains(["NONE", "CUSTOM_JWT"], gateway.authorizer_type)
    ])
    error_message = "mcp_gateways[*].authorizer_type must be NONE or CUSTOM_JWT."
  }

  validation {
    condition = alltrue([
      for gateway in values(var.mcp_gateways) :
      contains(["ENFORCE", "LOG_ONLY"], gateway.policy_mode)
    ])
    error_message = "mcp_gateways[*].policy_mode must be ENFORCE or LOG_ONLY."
  }

  validation {
    condition = alltrue([
      for key, gateway in var.mcp_gateways :
      can(regex("^([0-9A-Za-z]-?){1,100}$", "${replace(var.prefix, "_", "-")}-${replace(coalesce(gateway.name, key), "_", "-")}"))
    ])
    error_message = "MCP gateway physical names are built as <prefix>-<name-or-key> and must contain only letters, numbers, and hyphens, and be at most 100 characters."
  }

  validation {
    condition = alltrue(flatten([
      for gateway_key, gateway in var.mcp_gateways : [
        for target_key, target in gateway.targets :
        can(regex("^([0-9A-Za-z]-?){1,100}$", "${replace(var.prefix, "_", "-")}-${replace(coalesce(gateway.name, gateway_key), "_", "-")}-${replace(coalesce(target.name, target_key), "_", "-")}"))
      ]
    ]))
    error_message = "MCP target physical names are built as <prefix>-<gateway-name-or-key>-<target-name-or-key> and must contain only letters, numbers, and hyphens, and be at most 100 characters."
  }

  validation {
    condition = alltrue(flatten([
      for gateway in values(var.mcp_gateways) : [
        for target in values(gateway.targets) :
        startswith(target.endpoint, "https://")
      ]
    ]))
    error_message = "mcp_gateways[*].targets[*].endpoint must start with https://."
  }

  validation {
    condition = alltrue(flatten([
      for gateway in values(var.mcp_gateways) : [
        for target in values(gateway.targets) :
        target.credential_region == null || target.credential_service != null
      ]
    ]))
    error_message = "mcp_gateways[*].targets[*].credential_service is required when credential_region is set."
  }

  validation {
    condition = alltrue(flatten([
      for gateway in values(var.mcp_gateways) : [
        for target in values(gateway.targets) :
        contains(["NONE", "GATEWAY_IAM_ROLE", "CALLER_IAM", "JWT_PASSTHROUGH"], target.credential_provider)
      ]
    ]))
    error_message = "mcp_gateways[*].targets[*].credential_provider must be NONE, GATEWAY_IAM_ROLE, CALLER_IAM, or JWT_PASSTHROUGH."
  }
}
