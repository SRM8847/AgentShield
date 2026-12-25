mock_provider "aws" {
  override_during = plan

  mock_resource "aws_ecr_repository" {
    defaults = {
      arn = "arn:aws:ecr:ap-south-1:111122223333:repository/agentshield-dev-app"
    }
  }
}

run "immutable_registry" {
  command = plan

  assert {
    condition = (
      output.registry_security_configuration.tag_mutability
      == "IMMUTABLE"
    )

    error_message = "Container image tags must be immutable."
  }
}

run "registry_security_configuration" {
  command = plan

  assert {
    condition = (
      output.registry_security_configuration.scan_on_push &&
      output.registry_security_configuration.encryption == "AES256" &&
      !output.registry_security_configuration.force_delete
    )

    error_message = "Registry security requirements were not satisfied."
  }
}

run "separate_workload_identities" {
  command = plan

  assert {
    condition = length(distinct(concat(
      values(output.identity_contract.task_role_names),
      values(output.identity_contract.execution_role_names)
    ))) == 4

    error_message = "Four separate application and execution roles are required."
  }
}

run "restricted_ecs_trust" {
  command = plan

  assert {
    condition = (
      output.identity_contract.trust_policy.Statement[0].Principal.Service
      == "ecs-tasks.amazonaws.com"
    )

    error_message = "Only ECS tasks may assume workload roles."
  }
}

run "agent_cannot_access_secrets" {
  command = plan

  assert {
    condition = alltrue([
      for statement in output.identity_contract.execution_policies.agent.Statement :
      !contains(statement.Action, "secretsmanager:GetSecretValue")
    ])

    error_message = "Agent execution identity must not receive database secrets."
  }
}

run "conditional_integration_permissions" {
  command = plan

  assert {
    condition = (
      !output.identity_contract.bedrock_permissions_enabled &&
      output.identity_contract.gateway_secret_policy_count == 1
    )

    error_message = "Bedrock must remain disabled and gateway secret access must be configured."
  }
}

run "restricted_image_repository" {
  command = plan

  assert {
    condition = alltrue([
      for policy in values(output.identity_contract.execution_policies) :
      alltrue([
        for statement in policy.Statement :
        statement.Sid != "PullApprovedContainerImage" ||
        statement.Resource == "arn:aws:ecr:ap-south-1:111122223333:repository/agentshield-dev-app"
      ])
    ])

    error_message = "Image pull permissions must be restricted to the application registry."
  }
}
