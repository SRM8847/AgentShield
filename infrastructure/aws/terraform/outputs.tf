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

output "ecr_repository_url" {
  description = "Proposed application image registry."
  value       = module.ecr.repository_url
}

output "registry_security_configuration" {
  description = "ECR security configuration for validation."
  value       = module.ecr.security_configuration
}

output "identity_contract" {
  description = "IAM configuration for offline validation."
  value       = module.iam.identity_contract
}
