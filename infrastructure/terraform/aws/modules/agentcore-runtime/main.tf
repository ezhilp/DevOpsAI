locals {
  name_prefix         = substr(var.name, 0, 38)
  runtime_tags        = merge(var.tags, { Name = var.name })
  role_tags           = merge(var.tags, { Name = "${var.name}-role" })
  ecr_repository_name = coalesce(var.ecr_repository_name, lower(replace(var.image_name, "_", "-")))
  ecr_repository_url  = "${var.account_id}.dkr.ecr.${var.region}.amazonaws.com/${local.ecr_repository_name}"
  container_uri       = "${var.account_id}.dkr.ecr.${var.region}.amazonaws.com/${local.ecr_repository_name}:${var.image_tag}"
  log_group_prefix    = "/aws/bedrock-agentcore/runtimes/${var.prefix}"

  resource_policy_enabled = try(var.resource_policy.enabled, false)
  resource_policy_json    = try(var.resource_policy.policy_json, null)
}

resource "aws_iam_role" "runtime" {
  name_prefix        = "${local.name_prefix}-"
  assume_role_policy = data.aws_iam_policy_document.assume_role.json
  tags               = local.role_tags
}

resource "aws_iam_role_policy" "runtime" {
  name   = "${var.name}-runtime"
  role   = aws_iam_role.runtime.id
  policy = coalesce(var.permissions_policy_json, data.aws_iam_policy_document.runtime.json)
}

resource "aws_iam_role_policy_attachment" "managed" {
  for_each = toset(var.managed_policy_arns)

  role       = aws_iam_role.runtime.name
  policy_arn = each.value
}

resource "aws_bedrockagentcore_agent_runtime" "this" {
  agent_runtime_name = var.name
  description        = var.description
  role_arn           = aws_iam_role.runtime.arn
  environment_variables = merge(var.environment_variables, {
    ECR_REPOSITORY_NAME = local.ecr_repository_name
    ECR_REPOSITORY_URL  = local.ecr_repository_url
    IMAGE_NAME          = var.image_name
    IMAGE_TAG           = var.image_tag
    IMAGE_URI           = local.container_uri
  })

  agent_runtime_artifact {
    container_configuration {
      container_uri = local.container_uri
    }
  }

  lifecycle_configuration {
    idle_runtime_session_timeout = var.runtime_lifecycle.idle_runtime_session_timeout
    max_lifetime                 = var.runtime_lifecycle.max_lifetime
  }

  network_configuration {
    network_mode = var.network.mode

    dynamic "network_mode_config" {
      for_each = var.network.mode == "VPC" ? [var.network.vpc_config] : []
      content {
        security_groups = network_mode_config.value.security_group_ids
        subnets         = network_mode_config.value.subnet_ids
      }
    }
  }

  protocol_configuration {
    server_protocol = var.protocol
  }

  dynamic "request_header_configuration" {
    for_each = length(var.request_header_allowlist) == 0 ? [] : [1]
    content {
      request_header_allowlist = var.request_header_allowlist
    }
  }

  tags = local.runtime_tags

  depends_on = [
    aws_iam_role_policy.runtime,
    aws_iam_role_policy_attachment.managed
  ]
}

resource "aws_bedrockagentcore_resource_policy" "runtime" {
  count = local.resource_policy_enabled ? 1 : 0

  resource_arn = aws_bedrockagentcore_agent_runtime.this.agent_runtime_arn
  policy       = local.resource_policy_json != null ? local.resource_policy_json : data.aws_iam_policy_document.resource[0].json
}
