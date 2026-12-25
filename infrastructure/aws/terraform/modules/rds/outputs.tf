output "database_address" {
  description = "Private RDS database hostname."
  value       = aws_db_instance.this.address
}

output "database_port" {
  description = "PostgreSQL service port."
  value       = aws_db_instance.this.port
}

output "database_name" {
  description = "Application database name."
  value       = aws_db_instance.this.db_name
}

output "security_configuration" {
  description = "Database security properties for offline tests."

  value = {
    publicly_accessible     = aws_db_instance.this.publicly_accessible
    storage_encrypted       = aws_db_instance.this.storage_encrypted
    deletion_protection     = aws_db_instance.this.deletion_protection
    backup_retention_period = aws_db_instance.this.backup_retention_period
    skip_final_snapshot     = aws_db_instance.this.skip_final_snapshot
    managed_master_password = aws_db_instance.this.manage_master_user_password
    tls_required = anytrue([
      for parameter in aws_db_parameter_group.postgres.parameter :
      parameter.name == "rds.force_ssl" && parameter.value == "1"
    ])
  }
}
