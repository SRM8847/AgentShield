variable "name_prefix" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "application_subnet_ids" {
  type = list(string)
}

variable "security_group_ids" {
  type = map(string)
}

variable "repository_url" {
  type = string
}

variable "task_role_arns" {
  type = map(string)
}

variable "execution_role_arns" {
  type = map(string)
}

variable "log_group_names" {
  type = map(string)
}

variable "database_address" {
  type = string
}

variable "database_port" {
  type = number
}

variable "secret_arns" {
  type = map(string)
}
