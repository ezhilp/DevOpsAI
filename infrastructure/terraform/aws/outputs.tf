output "runtimes" {
  description = "AgentCore runtime outputs."
  value = {
    for key, runtime in module.runtime : key => {
      role_arn            = runtime.role_arn
      runtime_arn         = runtime.runtime_arn
      runtime_id          = runtime.runtime_id
      container_uri       = runtime.container_uri
      ecr_repository_name = runtime.ecr_repository_name
      ecr_repository_arn  = runtime.ecr_repository_arn
      ecr_repository_url  = runtime.ecr_repository_url
      image_name          = runtime.image_name
      image_tag           = runtime.image_tag
    }
  }
}

output "runtime_images" {
  description = "Image coordinates used by each AgentCore runtime."
  value = {
    for key, runtime in module.runtime : key => {
      ecr_repository_name = runtime.ecr_repository_name
      repository_url      = runtime.ecr_repository_url
      image_name          = runtime.image_name
      image_tag           = runtime.image_tag
      image_uri           = runtime.container_uri
    }
  }
}

output "mcp_gateways" {
  description = "AgentCore MCP gateway outputs."
  value = {
    for key, gateway in module.mcp_gateway : key => {
      gateway_arn = gateway.gateway_arn
      gateway_id  = gateway.gateway_id
      gateway_url = gateway.gateway_url
      policy_engine = {
        arn  = gateway.policy_engine_arn
        id   = gateway.policy_engine_id
        name = gateway.policy_engine_name
      }
    }
  }
}

output "mcp_gateway_targets" {
  description = "AgentCore MCP gateway target IDs."
  value = merge([
    for gateway_key, gateway in module.mcp_gateway : {
      for target_key, target in gateway.targets :
      "${gateway_key}.${target_key}" => target
    }
  ]...)
}

output "policy_update_inputs" {
  description = "Identifiers CI can use to create or update AgentCore policies outside Terraform."
  value = {
    runtimes = {
      for key, runtime in module.runtime : key => {
        runtime_arn = runtime.runtime_arn
        runtime_id  = runtime.runtime_id
      }
    }
    mcp_gateways = {
      for key, gateway in module.mcp_gateway : key => {
        gateway_arn = gateway.gateway_arn
        gateway_id  = gateway.gateway_id
        policy_engine = {
          arn  = gateway.policy_engine_arn
          id   = gateway.policy_engine_id
          name = gateway.policy_engine_name
        }
      }
    }
  }
}
