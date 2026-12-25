variable "aws_region" {
  description = "Target AWS region for a future deployment."
  type        = string
  default     = "ap-south-1"
}

variable "environment" {
  description = "Infrastructure environment identifier."
  type        = string
  default     = "dev"
}

variable "project_name" {
  description = "Project resource naming prefix."
  type        = string
  default     = "agentshield"
}

variable "vpc_cidr" {
  description = "IPv4 address range for the application VPC."
  type        = string
  default     = "10.40.0.0/16"

  validation {
    condition = (
      can(cidrnetmask(var.vpc_cidr)) &&
      can(cidrsubnet(var.vpc_cidr, 4, 9))
    )

    error_message = "Provide a valid IPv4 CIDR supporting the required subnets."
  }
}

variable "availability_zones" {
  description = "Two availability zones for the application and database tiers."
  type        = list(string)

  default = [
    "ap-south-1a",
    "ap-south-1b"
  ]

  validation {
    condition = (
      length(var.availability_zones) == 2 &&
      length(distinct(var.availability_zones)) == 2
    )

    error_message = "Exactly two distinct availability zones are required."
  }
}
