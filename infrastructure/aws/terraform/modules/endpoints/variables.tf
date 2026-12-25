variable "name_prefix" {
  type        = string
  description = "Endpoint resource naming prefix."
}

variable "aws_region" {
  type        = string
  description = "Target AWS region."
}

variable "vpc_id" {
  type        = string
  description = "Application VPC identifier."
}

variable "subnet_ids" {
  type        = list(string)
  description = "Private application subnets."
}

variable "route_table_id" {
  type        = string
  description = "Application route table."
}

variable "endpoint_security_group_id" {
  type        = string
  description = "Private endpoint security group."
}

variable "workload_security_group_ids" {
  type        = map(string)
  description = "Workload security groups permitted to retrieve image layers."
}

variable "enable_bedrock" {
  type        = bool
  description = "Enable optional Bedrock private connectivity."
  default     = false
}
