output "security_configuration" {
  description = "Private endpoint configuration for offline validation."

  value = {
    interface_services = keys(aws_vpc_endpoint.interface)

    private_dns_enabled = [
      for endpoint in values(aws_vpc_endpoint.interface) :
      endpoint.private_dns_enabled
    ]

    s3_endpoint_type   = aws_vpc_endpoint.s3.vpc_endpoint_type
    s3_endpoint_policy = local.s3_endpoint_policy
  }
}
