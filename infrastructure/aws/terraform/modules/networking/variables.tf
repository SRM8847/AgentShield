variable "name_prefix" {
  description = "Resource naming prefix."
  type        = string
}

variable "vpc_cidr" {
  description = "VPC IPv4 CIDR."
  type        = string
}

variable "availability_zones" {
  description = "Availability zones for private subnets."
  type        = list(string)
}
