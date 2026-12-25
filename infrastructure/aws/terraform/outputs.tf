output "vpc_id" {
  description = "AgentShield VPC."
  value       = module.networking.vpc_id
}

output "application_subnet_ids" {
  description = "Private application subnets."
  value       = module.networking.application_subnet_ids
}

output "database_subnet_ids" {
  description = "Private database subnets."
  value       = module.networking.database_subnet_ids
}

output "security_group_ids" {
  description = "Application security groups."
  value       = module.networking.security_group_ids
}

output "network_contract" {
  description = "Configured network properties for validation."
  value       = module.networking.network_contract
}
