locals {
  workloads = toset([
    "agent",
    "gateway"
  ])

  trust_policy = {
    Version = "2012-10-17"

    Statement = [
      {
        Effect = "Allow"

        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }

        Action = "sts:AssumeRole"

        Condition = {
          StringEquals = {
            "aws:SourceAccount" = var.aws_account_id
          }

          ArnLike = {
            "aws:SourceArn" = "arn:aws:ecs:${var.aws_region}:${var.aws_account_id}:*"
          }
        }
      }
    ]
  }
}

resource "aws_iam_role" "task" {
  for_each = local.workloads

  name               = "${var.name_prefix}-${each.key}-task"
  assume_role_policy = jsonencode(local.trust_policy)

  tags = {
    Component = each.key
    RoleType  = "ApplicationTask"
  }
}

resource "aws_iam_role" "execution" {
  for_each = local.workloads

  name               = "${var.name_prefix}-${each.key}-execution"
  assume_role_policy = jsonencode(local.trust_policy)

  tags = {
    Component = each.key
    RoleType  = "TaskExecution"
  }
}
