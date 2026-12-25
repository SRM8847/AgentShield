output "task_role_arns" {
  description = "Application task roles."

  value = {
    for name, role in aws_iam_role.task :
    name => role.arn
  }
}

output "execution_role_arns" {
  description = "ECS execution roles."

  value = {
    for name, role in aws_iam_role.execution :
    name => role.arn
  }
}

output "identity_contract" {
  description = "Configured IAM properties for offline tests."

  value = {
    task_role_names = {
      for name, role in aws_iam_role.task :
      name => role.name
    }

    execution_role_names = {
      for name, role in aws_iam_role.execution :
      name => role.name
    }

    trust_policy                = local.trust_policy
    execution_policies          = local.execution_policies
    bedrock_permissions_enabled = var.enable_bedrock_permissions
    gateway_secret_policy_count = length(aws_iam_role_policy.gateway_secrets)
  }
}
