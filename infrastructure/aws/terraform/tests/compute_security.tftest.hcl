mock_provider "aws" {
  override_during = plan

  mock_resource "aws_ecr_repository" {
    defaults = {
      arn            = "arn:aws:ecr:ap-south-1:111122223333:repository/agentshield-dev-app"
      repository_url = "111122223333.dkr.ecr.ap-south-1.amazonaws.com/agentshield-dev-app"
    }
  }

  mock_resource "aws_db_instance" {
    defaults = {
      address = "database.example.invalid"
    }
  }
}

run "required_private_endpoints" {
  command = plan

  assert {
    condition = (
      toset(output.endpoint_security_configuration.interface_services)
      == toset([
        "ecr.api",
        "ecr.dkr",
        "logs",
        "secretsmanager"
      ])
    )

    error_message = "Required private service endpoints must be configured."
  }
}

run "private_endpoint_dns" {
  command = plan

  assert {
    condition = alltrue(
      output.endpoint_security_configuration.private_dns_enabled
    )

    error_message = "Interface endpoints must enable private DNS."
  }
}

run "restricted_image_layer_access" {
  command = plan

  assert {
    condition = (
      output.endpoint_security_configuration.s3_endpoint_type == "Gateway" &&
      output.endpoint_security_configuration.s3_endpoint_policy.Statement[0].Action
      == ["s3:GetObject"] &&
      output.endpoint_security_configuration.s3_endpoint_policy.Statement[0].Resource
      == ["arn:aws:s3:::prod-ap-south-1-starport-layer-bucket/*"]
    )

    error_message = "S3 access must be restricted to ECR image layers."
  }
}

run "no_public_ecs_addresses" {
  command = plan

  assert {
    condition = !output.ecs_security_configuration.assign_public_ip

    error_message = "Gateway service must not receive public IP addresses."
  }
}

run "staged_service_configuration" {
  command = plan

  assert {
    condition = (
      output.ecs_security_configuration.desired_count == 0 &&
      !output.ecs_security_configuration.execute_command_enabled
    )

    error_message = "The unvalidated cloud workload must remain inactive."
  }
}

run "ecs_network_isolation" {
  command = plan

  assert {
    condition = alltrue([
      for mode in output.ecs_security_configuration.task_network_modes :
      mode == "awsvpc"
    ])

    error_message = "Each workload requires awsvpc networking."
  }
}

run "non_root_application_containers" {
  command = plan

  assert {
    condition = (
      output.ecs_security_configuration.agent_container.user == "1000:1000" &&
      output.ecs_security_configuration.gateway_container.user == "1000:1000"
    )

    error_message = "Application containers must use the non-root runtime identity."
  }
}

run "read_only_workload_filesystems" {
  command = plan

  assert {
    condition = (
      output.ecs_security_configuration.agent_container.readonlyRootFilesystem &&
      output.ecs_security_configuration.gateway_container.readonlyRootFilesystem &&
      output.ecs_security_configuration.opa_container.readonlyRootFilesystem
    )

    error_message = "Container root filesystems must be read-only."
  }
}

run "agent_secret_isolation" {
  command = plan

  assert {
    condition = (
      !contains(keys(output.ecs_security_configuration.agent_container), "secrets") &&
      length(output.ecs_security_configuration.gateway_container.secrets) == 2
    )

    error_message = "Database secrets must be delivered only to the gateway."
  }
}
