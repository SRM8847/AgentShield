locals {
  execution_policies = {
    for workload in local.workloads :

    workload => {
      Version = "2012-10-17"

      Statement = [
        {
          Sid      = "AuthenticateToECR"
          Effect   = "Allow"
          Action   = ["ecr:GetAuthorizationToken"]
          Resource = "*"
        },
        {
          Sid    = "PullApprovedContainerImage"
          Effect = "Allow"

          Action = [
            "ecr:BatchGetImage",
            "ecr:GetDownloadUrlForLayer",
            "ecr:BatchCheckLayerAvailability"
          ]

          Resource = var.repository_arn
        },
        {
          Sid    = "DeliverWorkloadLogs"
          Effect = "Allow"

          Action = [
            "logs:CreateLogStream",
            "logs:PutLogEvents"
          ]

          Resource = "arn:aws:logs:${var.aws_region}:${var.aws_account_id}:log-group:/ecs/${var.name_prefix}/${workload}:log-stream:*"
        }
      ]
    }
  }
}

resource "aws_iam_role_policy" "execution" {
  for_each = local.execution_policies

  name   = "${var.name_prefix}-${each.key}-execution-policy"
  role   = aws_iam_role.execution[each.key].name
  policy = jsonencode(each.value)
}

resource "aws_iam_role_policy" "gateway_secrets" {
  count = length(var.gateway_secret_arns) > 0 ? 1 : 0

  name = "${var.name_prefix}-gateway-secret-access"
  role = aws_iam_role.execution["gateway"].name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid      = "ReadApprovedDatabaseSecrets"
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = var.gateway_secret_arns
      }
    ]
  })
}
