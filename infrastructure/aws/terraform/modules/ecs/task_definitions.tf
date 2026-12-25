locals {
  workloads = toset(["agent", "gateway"])

  gateway_url = "http://gateway.${var.name_prefix}.internal:8000"

  log_configurations = {
    for workload in local.workloads :

    workload => {
      logDriver = "awslogs"

      options = {
        awslogs-group         = var.log_group_names[workload]
        awslogs-region        = var.aws_region
        awslogs-stream-prefix = workload
      }
    }
  }

  common_application = {
    image                  = "${var.repository_url}:app-release"
    essential              = true
    user                   = "1000:1000"
    readonlyRootFilesystem = true

    linuxParameters = {
      capabilities = {
        drop = ["ALL"]
      }
    }

    mountPoints = [
      {
        sourceVolume  = "runtime-tmp"
        containerPath = "/tmp"
        readOnly      = false
      },
      {
        sourceVolume  = "runtime-audit"
        containerPath = "/var/log/agentshield"
        readOnly      = false
      },
      {
        sourceVolume  = "runtime-config"
        containerPath = "/run/agentshield"
        readOnly      = false
      }
    ]
  }

  agent_container = merge(
    local.common_application,
    {
      name       = "agent"
      entryPoint = ["python", "-m", "app.agent"]

      environment = [
        {
          name  = "AGENTSHIELD_GATEWAY_URL"
          value = local.gateway_url
        },
        {
          name  = "AGENTSHIELD_OLLAMA_URL"
          value = "http://ollama.invalid:11434"
        },
        {
          name  = "AGENTSHIELD_AUDIT_DIR"
          value = "/var/log/agentshield"
        }
      ]

      logConfiguration = local.log_configurations["agent"]
    }
  )

  gateway_container = merge(
    local.common_application,
    {
      name = "gateway"

      portMappings = [
        {
          containerPort = 8000
          protocol      = "tcp"
        }
      ]

      environment = [
        {
          name  = "AGENTSHIELD_DB_HOST"
          value = var.database_address
        },
        {
          name  = "AGENTSHIELD_DB_PORT"
          value = tostring(var.database_port)
        },
        {
          name  = "AGENTSHIELD_OPA_URL"
          value = "http://127.0.0.1:8181"
        },
        {
          name  = "AGENTSHIELD_OLLAMA_URL"
          value = "http://ollama.invalid:11434"
        },
        {
          name  = "AGENTSHIELD_CONFIG_DIR"
          value = "/run/agentshield"
        },
        {
          name  = "AGENTSHIELD_AUDIT_DIR"
          value = "/var/log/agentshield"
        }
      ]

      secrets = [
        {
          name      = "AGENTSHIELD_DB_READER_PASSWORD"
          valueFrom = var.secret_arns["reader"]
        },
        {
          name      = "AGENTSHIELD_DB_APPROVAL_PASSWORD"
          valueFrom = var.secret_arns["approval"]
        }
      ]

      logConfiguration = local.log_configurations["gateway"]
    }
  )

  opa_container = {
    name                   = "opa"
    image                  = "${var.repository_url}:opa-policy-release"
    essential              = true
    user                   = "1000:1000"
    readonlyRootFilesystem = true

    command = [
      "run",
      "--server",
      "--addr=127.0.0.1:8181",
      "--authorization=basic",
      "/policies/authorization.rego",
      "/policies/api_authz.rego"
    ]

    linuxParameters = {
      capabilities = {
        drop = ["ALL"]
      }
    }

    logConfiguration = local.log_configurations["gateway"]
  }
}

resource "aws_ecs_task_definition" "workload" {
  for_each = local.workloads

  family                   = "${var.name_prefix}-${each.key}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"

  cpu    = "1024"
  memory = "2048"

  task_role_arn      = var.task_role_arns[each.key]
  execution_role_arn = var.execution_role_arns[each.key]

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  volume {
    name = "runtime-tmp"
  }

  volume {
    name = "runtime-audit"
  }

  volume {
    name = "runtime-config"
  }

  container_definitions = (
    each.key == "agent"
    ? jsonencode([local.agent_container])
    : jsonencode([
      local.gateway_container,
      local.opa_container
    ])
  )

  tags = {
    Component = each.key
  }
}
