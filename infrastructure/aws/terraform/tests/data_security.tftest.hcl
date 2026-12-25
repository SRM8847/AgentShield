mock_provider "aws" {
  override_during = plan
}

run "private_database" {
  command = plan

  assert {
    condition = !output.database_security_configuration.publicly_accessible

    error_message = "RDS must not be publicly accessible."
  }
}

run "database_encryption" {
  command = plan

  assert {
    condition = (
      output.database_security_configuration.storage_encrypted &&
      output.database_security_configuration.tls_required
    )

    error_message = "Database storage encryption and TLS must be configured."
  }
}

run "database_deletion_protection" {
  command = plan

  assert {
    condition = (
      output.database_security_configuration.deletion_protection &&
      !output.database_security_configuration.skip_final_snapshot
    )

    error_message = "Database deletion and snapshot safeguards are required."
  }
}

run "database_backup_retention" {
  command = plan

  assert {
    condition = (
      output.database_security_configuration.backup_retention_period >= 7
    )

    error_message = "At least seven days of backup retention are required."
  }
}

run "managed_database_password" {
  command = plan

  assert {
    condition = (
      output.database_security_configuration.managed_master_password
    )

    error_message = "The database administrator password must be managed by RDS."
  }
}

run "separate_database_secrets" {
  command = plan

  assert {
    condition = (
      toset(output.secret_security_configuration.names)
      == toset(["reader", "approval"])
    )

    error_message = "Separate reader and approval secrets are required."
  }
}

run "secret_recovery_protection" {
  command = plan

  assert {
    condition = alltrue([
      for window in output.secret_security_configuration.recovery_windows :
      window >= 7
    ])

    error_message = "Secrets must have a recovery period."
  }
}

run "workload_log_retention" {
  command = plan

  assert {
    condition = (
      output.observability_configuration.agent == 30 &&
      output.observability_configuration.gateway == 30
    )

    error_message = "Both workloads must have configured log retention."
  }
}
