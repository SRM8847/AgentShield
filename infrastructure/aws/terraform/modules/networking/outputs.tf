output "vpc_id" {
  description = "Application VPC identifier."
  value       = aws_vpc.this.id
}

output "application_subnet_ids" {
  description = "Private application subnet identifiers."
  value       = aws_subnet.application[*].id
}

output "database_subnet_ids" {
  description = "Private database subnet identifiers."
  value       = aws_subnet.database[*].id
}

output "application_route_table_id" {
  description = "Private application route table."
  value       = aws_route_table.application.id
}

output "security_group_ids" {
  description = "Security group identifiers by component."

  value = {
    for name, group in aws_security_group.workload :
    name => group.id
  }
}

output "network_contract" {
  description = "Configured network properties used by offline tests."

  value = {
    application_public_ip = [
      for subnet in aws_subnet.application :
      subnet.map_public_ip_on_launch
    ]

    database_public_ip = [
      for subnet in aws_subnet.database :
      subnet.map_public_ip_on_launch
    ]

    application_cidrs = aws_subnet.application[*].cidr_block

    database_cidrs = aws_subnet.database[*].cidr_block

    connections = local.service_connections
  }
}
