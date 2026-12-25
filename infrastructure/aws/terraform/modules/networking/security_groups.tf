locals {
  security_groups = {
    agent        = "Restricted AI agent workload"
    gateway      = "AgentShield security gateway"
    database     = "Restricted PostgreSQL database"
    endpoints    = "Private AWS service endpoints"
    loadbalancer = "Internal application load balancer"
  }

  service_connections = {
    agent_to_gateway = {
      source      = "agent"
      destination = "gateway"
      port        = 8000
    }

    gateway_to_database = {
      source      = "gateway"
      destination = "database"
      port        = 5432
    }

    agent_to_endpoints = {
      source      = "agent"
      destination = "endpoints"
      port        = 443
    }

    gateway_to_endpoints = {
      source      = "gateway"
      destination = "endpoints"
      port        = 443
    }

    loadbalancer_to_gateway = {
      source      = "loadbalancer"
      destination = "gateway"
      port        = 8000
    }
  }
}

resource "aws_security_group" "workload" {
  for_each = local.security_groups

  name        = "${var.name_prefix}-${each.key}"
  description = each.value
  vpc_id      = aws_vpc.this.id

  tags = {
    Name      = "${var.name_prefix}-${each.key}"
    Component = each.key
  }
}

resource "aws_vpc_security_group_ingress_rule" "service" {
  for_each = local.service_connections

  security_group_id = aws_security_group.workload[
    each.value.destination
  ].id

  referenced_security_group_id = aws_security_group.workload[
    each.value.source
  ].id

  description = replace(each.key, "_", " ")

  ip_protocol = "tcp"
  from_port   = each.value.port
  to_port     = each.value.port
}

resource "aws_vpc_security_group_egress_rule" "service" {
  for_each = local.service_connections

  security_group_id = aws_security_group.workload[
    each.value.source
  ].id

  referenced_security_group_id = aws_security_group.workload[
    each.value.destination
  ].id

  description = replace(each.key, "_", " ")

  ip_protocol = "tcp"
  from_port   = each.value.port
  to_port     = each.value.port
}
