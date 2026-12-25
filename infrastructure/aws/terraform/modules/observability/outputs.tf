output "log_group_names" {
  description = "CloudWatch log groups by workload."

  value = {
    for name, group in aws_cloudwatch_log_group.workload :
    name => group.name
  }
}

output "security_configuration" {
  description = "Configured log retention for offline tests."

  value = {
    for name, group in aws_cloudwatch_log_group.workload :
    name => group.retention_in_days
  }
}
