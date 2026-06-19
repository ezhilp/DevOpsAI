data "aws_caller_identity" "current" {}
data "aws_partition" "current" {}
data "aws_region" "current" {}

locals {
  normalized_prefix = replace(var.prefix, "-", "_")
  gateway_prefix    = replace(var.prefix, "_", "-")
  common_tags       = merge(var.tags, { Project = var.prefix })

  runtime_names = {
    for key, runtime in var.runtimes :
    key => "${local.normalized_prefix}_${replace(coalesce(runtime.name, key), "-", "_")}"
  }

  gateway_names = {
    for key, gateway in var.mcp_gateways :
    key => "${local.gateway_prefix}-${replace(coalesce(gateway.name, key), "_", "-")}"
  }

  gateway_targets = {
    for gateway_key, gateway in var.mcp_gateways :
    gateway_key => {
      for target_key, target in gateway.targets :
      target_key => merge(target, {
        name = "${local.gateway_names[gateway_key]}-${replace(coalesce(target.name, target_key), "_", "-")}"
      })
    }
  }
}

module "runtime" {
  source   = "./modules/agentcore-runtime"
  for_each = var.runtimes

  prefix                   = local.normalized_prefix
  name                     = local.runtime_names[each.key]
  description              = coalesce(each.value.description, "DevOpsAI AgentCore runtime ${each.key}")
  region                   = data.aws_region.current.region
  account_id               = data.aws_caller_identity.current.account_id
  partition                = data.aws_partition.current.partition
  protocol                 = each.value.protocol
  image_name               = coalesce(each.value.image_name, each.key)
  image_tag                = each.value.image_tag
  ecr_repository_name      = each.value.ecr_repository_name
  environment_variables    = each.value.environment_variables
  managed_policy_arns      = each.value.managed_policy_arns
  permissions_policy_json  = each.value.permissions_policy_json
  network                  = each.value.network
  runtime_lifecycle        = each.value.lifecycle
  request_header_allowlist = each.value.request_header_allowlist
  resource_policy          = each.value.resource_policy
  tags                     = merge(local.common_tags, each.value.tags, { Name = local.runtime_names[each.key] })
}

module "mcp_gateway" {
  source   = "./modules/agentcore-gateway"
  for_each = var.mcp_gateways

  prefix                    = local.normalized_prefix
  name                      = local.gateway_names[each.key]
  description               = coalesce(each.value.description, "DevOpsAI AgentCore MCP gateway ${each.key}")
  authorizer_type           = each.value.authorizer_type
  exception_level           = each.value.exception_level
  kms_key_arn               = each.value.kms_key_arn
  gateway_role_policy_json  = each.value.gateway_role_policy_json
  policy_engine_name        = "${local.normalized_prefix}_${replace(coalesce(each.value.policy_engine_name, "${each.key}_policy"), "-", "_")}"
  policy_engine_description = coalesce(each.value.policy_engine_description, "DevOpsAI AgentCore policy engine for MCP gateway ${each.key}")
  policy_mode               = each.value.policy_mode
  mcp                       = each.value.mcp
  targets                   = local.gateway_targets[each.key]
  tags                      = merge(local.common_tags, each.value.tags, { Name = local.gateway_names[each.key] })
}
