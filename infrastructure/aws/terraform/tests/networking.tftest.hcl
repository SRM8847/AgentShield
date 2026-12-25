mock_provider "aws" {}

run "private_subnet_configuration" {
  command = plan

  assert {
    condition = alltrue([
      for enabled in output.network_contract.application_public_ip :
      !enabled
    ])

    error_message = "Application subnets must not assign public IPs."
  }

  assert {
    condition = alltrue([
      for enabled in output.network_contract.database_public_ip :
      !enabled
    ])

    error_message = "Database subnets must not assign public IPs."
  }
}

run "multi_az_network_configuration" {
  command = plan

  assert {
    condition = length(
      output.network_contract.application_cidrs
    ) == 2

    error_message = "Two application subnets are required."
  }

  assert {
    condition = length(
      output.network_contract.database_cidrs
    ) == 2

    error_message = "Two database subnets are required."
  }
}

run "agent_database_isolation" {
  command = plan

  assert {
    condition = alltrue([
      for connection in values(output.network_contract.connections) :
      !(connection.source == "agent" && connection.destination == "database")
    ])

    error_message = "Direct agent-to-database access must not be permitted."
  }
}

run "gateway_database_access" {
  command = plan

  assert {
    condition = (
      output.network_contract.connections.gateway_to_database.source == "gateway" &&
      output.network_contract.connections.gateway_to_database.destination == "database" &&
      output.network_contract.connections.gateway_to_database.port == 5432
    )

    error_message = "PostgreSQL access must be restricted to the gateway."
  }
}

run "gateway_tool_execution_boundary" {
  command = plan

  assert {
    condition = (
      output.network_contract.connections.agent_to_gateway.source == "agent" &&
      output.network_contract.connections.agent_to_gateway.destination == "gateway" &&
      output.network_contract.connections.agent_to_gateway.port == 8000
    )

    error_message = "Agent tool operations must use the security gateway."
  }
}
