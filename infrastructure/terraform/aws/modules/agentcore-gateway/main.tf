locals {
  gateway_tags       = merge(var.tags, { Name = var.name })
  gateway_role_tags  = merge(var.tags, { Name = "${var.name}-role" })
  policy_engine_tags = merge(var.tags, { Name = var.policy_engine_name })
}

resource "aws_iam_role" "gateway" {
  name_prefix        = "${substr(var.name, 0, 38)}-"
  assume_role_policy = data.aws_iam_policy_document.assume_role.json
  tags               = local.gateway_role_tags
}

resource "aws_iam_role_policy" "gateway" {
  name   = "${var.name}-gateway"
  role   = aws_iam_role.gateway.id
  policy = coalesce(var.gateway_role_policy_json, data.aws_iam_policy_document.gateway.json)
}

resource "aws_bedrockagentcore_policy_engine" "this" {
  name        = var.policy_engine_name
  description = var.policy_engine_description
  tags        = local.policy_engine_tags
}

resource "aws_bedrockagentcore_gateway" "this" {
  name            = var.name
  description     = var.description
  role_arn        = aws_iam_role.gateway.arn
  authorizer_type = var.authorizer_type
  exception_level = var.exception_level
  kms_key_arn     = var.kms_key_arn
  protocol_type   = "MCP"
  tags            = local.gateway_tags

  policy_engine_configuration {
    arn  = aws_bedrockagentcore_policy_engine.this.policy_engine_arn
    mode = var.policy_mode
  }

  protocol_configuration {
    mcp {
      instructions       = var.mcp.instructions
      search_type        = var.mcp.search_type
      supported_versions = var.mcp.supported_versions

      dynamic "session_configuration" {
        for_each = var.mcp.session_timeout_in_seconds == null ? [] : [var.mcp.session_timeout_in_seconds]
        content {
          session_timeout_in_seconds = session_configuration.value
        }
      }

      dynamic "streaming_configuration" {
        for_each = var.mcp.enable_response_streaming == null ? [] : [var.mcp.enable_response_streaming]
        content {
          enable_response_streaming = streaming_configuration.value
        }
      }
    }
  }

  depends_on = [
    aws_iam_role_policy.gateway
  ]
}

resource "aws_bedrockagentcore_gateway_target" "mcp" {
  for_each = var.targets

  gateway_identifier = aws_bedrockagentcore_gateway.this.gateway_id
  name               = coalesce(each.value.name, "${var.name}-${replace(each.key, "_", "-")}")
  description        = each.value.description

  dynamic "credential_provider_configuration" {
    for_each = each.value.credential_provider == "NONE" ? [] : [each.value]
    content {
      dynamic "gateway_iam_role" {
        for_each = credential_provider_configuration.value.credential_provider == "GATEWAY_IAM_ROLE" ? [1] : []
        content {
          region  = credential_provider_configuration.value.credential_region
          service = credential_provider_configuration.value.credential_service
        }
      }

      dynamic "caller_iam_credentials" {
        for_each = credential_provider_configuration.value.credential_provider == "CALLER_IAM" ? [1] : []
        content {
          region  = coalesce(credential_provider_configuration.value.credential_region, data.aws_region.current.region)
          service = coalesce(credential_provider_configuration.value.credential_service, "execute-api")
        }
      }

      dynamic "jwt_passthrough" {
        for_each = credential_provider_configuration.value.credential_provider == "JWT_PASSTHROUGH" ? [1] : []
        content {}
      }
    }
  }

  dynamic "metadata_configuration" {
    for_each = (
      length(each.value.allowed_query_parameters) > 0 ||
      length(each.value.allowed_request_headers) > 0 ||
      length(each.value.allowed_response_headers) > 0
    ) ? [each.value] : []
    content {
      allowed_query_parameters = length(metadata_configuration.value.allowed_query_parameters) > 0 ? metadata_configuration.value.allowed_query_parameters : null
      allowed_request_headers  = length(metadata_configuration.value.allowed_request_headers) > 0 ? metadata_configuration.value.allowed_request_headers : null
      allowed_response_headers = length(metadata_configuration.value.allowed_response_headers) > 0 ? metadata_configuration.value.allowed_response_headers : null
    }
  }

  target_configuration {
    mcp {
      mcp_server {
        endpoint     = each.value.endpoint
        listing_mode = each.value.listing_mode
      }
    }
  }
}
