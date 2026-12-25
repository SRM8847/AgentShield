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

output "database_address" {
  description = "Private database endpoint."
  value       = module.rds.database_address
}

output "database_security_configuration" {
  description = "RDS configuration for offline security validation."
  value       = module.rds.security_configuration
}

output "secret_security_configuration" {
  description = "Secret metadata for offline validation."
  value       = module.secrets.security_configuration
}

output "observability_configuration" {
  description = "CloudWatch retention settings."
  value       = module.observability.security_configuration
}

output "endpoint_security_configuration" {
  description = "Private connectivity configuration."
  value       = module.endpoints.security_configuration
}

output "ecs_security_configuration" {
  description = "Staged compute configuration."
  value       = module.ecs.security_configuration
}

output "ecs_cluster_name" {
  description = "Proposed ECS cluster."
  value       = module.ecs.cluster_name
}
