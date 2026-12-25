resource "aws_cloudwatch_log_group" "workload" {
  for_each = toset([
    "agent",
    "gateway"
  ])

  name = "/ecs/${var.name_prefix}/${each.key}"

  retention_in_days = var.retention_in_days

  tags = {
    Component = each.key
    Purpose   = "application-telemetry"
  }
}
