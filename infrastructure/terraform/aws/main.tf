data "aws_caller_identity" "current" {}
data "aws_partition" "current" {}
data "aws_region" "current" {}

locals {
  normalized_prefix = replace(var.prefix, "-", "_")
  common_tags       = merge(var.tags, { Project = var.prefix })
}

module "runtime" {
  source   = "./modules/agentcore-runtime"
  for_each = var.runtimes

  prefix                   = local.normalized_prefix
  name                     = coalesce(each.value.name, "${local.normalized_prefix}_${replace(each.key, "-", "_")}")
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
  tags                     = merge(local.common_tags, each.value.tags)
}
