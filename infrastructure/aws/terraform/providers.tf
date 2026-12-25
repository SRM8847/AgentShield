provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "AgentShield"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}
