locals {
  interface_services = toset(concat(
    [
      "ecr.api",
      "ecr.dkr",
      "logs",
      "secretsmanager"
    ],
    var.enable_bedrock ? ["bedrock-runtime"] : []
  ))

  s3_endpoint_policy = {
    Version = "2012-10-17"

    Statement = [
      {
        Effect    = "Allow"
        Principal = "*"
        Action    = ["s3:GetObject"]

        Resource = [
          "arn:aws:s3:::prod-${var.aws_region}-starport-layer-bucket/*"
        ]
      }
    ]
  }
}

resource "aws_vpc_endpoint" "interface" {
  for_each = local.interface_services

  vpc_id            = var.vpc_id
  service_name      = "com.amazonaws.${var.aws_region}.${each.key}"
  vpc_endpoint_type = "Interface"

  subnet_ids          = var.subnet_ids
  private_dns_enabled = true

  security_group_ids = [
    var.endpoint_security_group_id
  ]

  tags = {
    Name = "${var.name_prefix}-${each.key}"
  }
}

resource "aws_vpc_endpoint" "s3" {
  vpc_id            = var.vpc_id
  service_name      = "com.amazonaws.${var.aws_region}.s3"
  vpc_endpoint_type = "Gateway"

  route_table_ids = [
    var.route_table_id
  ]

  policy = jsonencode(local.s3_endpoint_policy)

  tags = {
    Name = "${var.name_prefix}-s3"
  }
}

resource "aws_vpc_security_group_egress_rule" "image_layers" {
  for_each = var.workload_security_group_ids

  security_group_id = each.value
  prefix_list_id    = aws_vpc_endpoint.s3.prefix_list_id

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443

  description = "Allow ECR image layer retrieval through S3 gateway endpoint."
}
