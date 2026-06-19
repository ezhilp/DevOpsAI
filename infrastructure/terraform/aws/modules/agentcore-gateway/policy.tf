data "aws_region" "current" {}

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

data "aws_iam_policy_document" "gateway" {
  statement {
    sid    = "AgentCoreGatewayAccess"
    effect = "Allow"
    actions = [
      "bedrock-agentcore:*"
    ]
    resources = ["*"]
  }
}
