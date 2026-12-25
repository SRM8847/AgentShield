resource "aws_iam_role_policy" "agent_inference" {
  count = var.enable_bedrock_permissions ? 1 : 0

  name = "${var.name_prefix}-agent-inference"
  role = aws_iam_role.task["agent"].name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Effect = "Allow"
        Action = ["bedrock:InvokeModel"]

        Resource = "arn:aws:bedrock:${var.aws_region}::foundation-model/${var.approved_model_id}"
      }
    ]
  })

  lifecycle {
    precondition {
      condition     = var.approved_model_id != "__APPROVED_MODEL_ID__"
      error_message = "Select an approved Bedrock model before enabling inference permissions."
    }
  }
}

resource "aws_iam_role_policy" "gateway_embedding" {
  count = var.enable_bedrock_permissions ? 1 : 0

  name = "${var.name_prefix}-gateway-embedding"
  role = aws_iam_role.task["gateway"].name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Effect = "Allow"
        Action = ["bedrock:InvokeModel"]

        Resource = "arn:aws:bedrock:${var.aws_region}::foundation-model/amazon.titan-embed-text-v2:0"
      }
    ]
  })
}
