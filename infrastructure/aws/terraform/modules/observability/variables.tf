variable "name_prefix" {
  description = "Application resource naming prefix."
  type        = string
}

variable "retention_in_days" {
  description = "CloudWatch application log retention."
  type        = number
  default     = 30
}
