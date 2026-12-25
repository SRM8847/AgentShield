variable "name_prefix" {
  description = "Database resource naming prefix."
  type        = string
}

variable "database_subnet_ids" {
  description = "Private database subnet identifiers."
  type        = list(string)
}

variable "database_security_group_id" {
  description = "Restricted database security group."
  type        = string
}

variable "instance_class" {
  description = "RDS instance class for a future deployment."
  type        = string
  default     = "db.t4g.small"
}

variable "multi_az" {
  description = "Enable Multi-AZ database deployment."
  type        = bool
  default     = false
}
