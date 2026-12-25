variable "name_prefix" {
  description = "IAM resource naming prefix."
  type        = string
}

variable "aws_region" {
  description = "Target AWS region."
  type        = string
}

variable "aws_account_id" {
  description = "Account identifier for trust relationships."
  type        = string
}

variable "repository_arn" {
  description = "Approved application image repository."
  type        = string
}

variable "enable_bedrock_permissions" {
  description = "Enable permissions for a future Bedrock adapter."
  type        = bool
  default     = false
}

variable "approved_model_id" {
  description = "Approved foundation model identifier."
  type        = string
  default     = "__APPROVED_MODEL_ID__"
}

variable "gateway_secret_arns" {
  description = "Approved database secrets for gateway execution."
  type        = list(string)
  default     = []
}
