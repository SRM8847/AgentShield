output "gateway_secret_arns" {
  description = "Secret resources accessible to gateway execution."

  value = [
    aws_secretsmanager_secret.database["reader"].arn,
    aws_secretsmanager_secret.database["approval"].arn
  ]
}

output "secret_arns" {
  description = "Secret identifiers by database role."

  value = {
    for name, secret in aws_secretsmanager_secret.database :
    name => secret.arn
  }
}

output "security_configuration" {
  description = "Secret metadata configuration for offline tests."

  value = {
    names = keys(aws_secretsmanager_secret.database)

    recovery_windows = [
      for secret in values(aws_secretsmanager_secret.database) :
      secret.recovery_window_in_days
    ]
  }
}
