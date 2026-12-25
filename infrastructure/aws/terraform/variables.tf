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

variable "aws_account_id" {
  description = "Example account identifier for offline validation. Replace before deployment."
  type        = string
  default     = "111122223333"

  validation {
    condition = can(
      regex("^[0-9]{12}$", var.aws_account_id)
    )

    error_message = "AWS account IDs must contain 12 digits."
  }
}

variable "enable_bedrock_permissions" {
  description = "Enable future Bedrock integration permissions."
  type        = bool
  default     = false
}

variable "approved_model_id" {
  description = "Foundation model selected for a future adapter."
  type        = string
  default     = "__APPROVED_MODEL_ID__"
}
