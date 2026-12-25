output "cluster_name" {
  description = "Proposed ECS cluster name."
  value       = aws_ecs_cluster.this.name
}

output "task_definition_arns" {
  description = "Task definitions for future deployment."

  value = {
    for name, task in aws_ecs_task_definition.workload :
    name => task.arn
  }
}

output "security_configuration" {
  description = "ECS security configuration for offline tests."

  value = {
    desired_count = aws_ecs_service.gateway.desired_count

    assign_public_ip = aws_ecs_service.gateway.network_configuration[0].assign_public_ip

    execute_command_enabled = aws_ecs_service.gateway.enable_execute_command

    task_network_modes = [
      for task in values(aws_ecs_task_definition.workload) :
      task.network_mode
    ]

    agent_container   = local.agent_container
    gateway_container = local.gateway_container
    opa_container     = local.opa_container
  }
}
