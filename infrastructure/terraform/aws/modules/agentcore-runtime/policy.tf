data "aws_iam_policy_document" "assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["bedrock-agentcore.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "runtime" {
  statement {
    sid    = "ECRTokenAccess"
    effect = "Allow"
    actions = [
      "ecr:GetAuthorizationToken"
    ]
    resources = ["*"]
  }

  statement {
    sid    = "ECRImageAccess"
    effect = "Allow"
    actions = [
      "ecr:BatchGetImage",
      "ecr:GetDownloadUrlForLayer"
    ]
    resources = [
      "arn:${var.partition}:ecr:${var.region}:${var.account_id}:repository/${local.ecr_repository_name}"
    ]
  }

  statement {
    sid    = "AgentRuntimeLogGroupAccess"
    effect = "Allow"
    actions = [
      "logs:DescribeLogStreams",
      "logs:CreateLogGroup"
    ]
    resources = [
      "arn:${var.partition}:logs:${var.region}:${var.account_id}:log-group:${local.log_group_prefix}*"
    ]
  }

  statement {
    sid       = "DescribeLogGroups"
    effect    = "Allow"
    actions   = ["logs:DescribeLogGroups"]
    resources = ["arn:${var.partition}:logs:${var.region}:${var.account_id}:log-group:*"]
  }

  statement {
    sid    = "AgentRuntimeLogStreamAccess"
    effect = "Allow"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents"
    ]
    resources = [
      "arn:${var.partition}:logs:${var.region}:${var.account_id}:log-group:${local.log_group_prefix}*:log-stream:*"
    ]
  }

  statement {
    sid    = "XRayTelemetry"
    effect = "Allow"
    actions = [
      "xray:PutTraceSegments",
      "xray:PutTelemetryRecords",
      "xray:GetSamplingRules",
      "xray:GetSamplingTargets"
    ]
    resources = ["*"]
  }

  statement {
    sid       = "CloudWatchMetrics"
    effect    = "Allow"
    actions   = ["cloudwatch:PutMetricData"]
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "cloudwatch:namespace"
      values   = ["bedrock-agentcore"]
    }
  }

  statement {
    sid    = "GetAgentAccessToken"
    effect = "Allow"
    actions = [
      "bedrock-agentcore:GetWorkloadAccessToken",
      "bedrock-agentcore:GetWorkloadAccessTokenForUserId"
    ]
    resources = [
      "arn:${var.partition}:bedrock-agentcore:${var.region}:${var.account_id}:workload-identity-directory/default",
      "arn:${var.partition}:bedrock-agentcore:${var.region}:${var.account_id}:workload-identity-directory/default/workload-identity/${var.prefix}*"
    ]
  }

  statement {
    sid    = "BedrockModelInvocation"
    effect = "Allow"
    actions = [
      "bedrock:InvokeModel",
      "bedrock:InvokeModelWithResponseStream"
    ]
    resources = [
      "arn:${var.partition}:bedrock:*::foundation-model/*",
      "arn:${var.partition}:bedrock:${var.region}:${var.account_id}:*"
    ]
  }

  statement {
    sid    = "InvokePrefixedAgentRuntimes"
    effect = "Allow"
    actions = [
      "bedrock-agentcore:InvokeAgentRuntime",
      "bedrock-agentcore:GetAgentCard"
    ]
    resources = [
      "arn:${var.partition}:bedrock-agentcore:${var.region}:${var.account_id}:runtime/${var.prefix}*"
    ]
  }
}

data "aws_iam_policy_document" "resource" {
  count = local.resource_policy_enabled && local.resource_policy_json == null ? 1 : 0

  statement {
    sid     = "AllowRuntimeAccess"
    effect  = "Allow"
    actions = var.resource_policy.actions
    resources = [
      aws_bedrockagentcore_agent_runtime.this.agent_runtime_arn
    ]

    principals {
      type        = "AWS"
      identifiers = var.resource_policy.allowed_principal_arns
    }

    dynamic "condition" {
      for_each = length(var.resource_policy.source_vpc_ids) == 0 ? [] : [1]
      content {
        test     = "StringEquals"
        variable = "aws:SourceVpc"
        values   = var.resource_policy.source_vpc_ids
      }
    }

    dynamic "condition" {
      for_each = length(var.resource_policy.source_vpce_ids) == 0 ? [] : [1]
      content {
        test     = "StringEquals"
        variable = "aws:SourceVpce"
        values   = var.resource_policy.source_vpce_ids
      }
    }
  }
}
