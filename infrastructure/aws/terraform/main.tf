module "networking" {
  source = "./modules/networking"

  name_prefix = "${var.project_name}-${var.environment}"

  vpc_cidr           = var.vpc_cidr
  availability_zones = var.availability_zones
}

module "ecr" {
  source = "./modules/ecr"

  name_prefix = "${var.project_name}-${var.environment}"
}

module "iam" {

  gateway_secret_arns = module.secrets.gateway_secret_arns

  source = "./modules/iam"

  name_prefix = "${var.project_name}-${var.environment}"

  aws_region     = var.aws_region
  aws_account_id = var.aws_account_id

  repository_arn = module.ecr.repository_arn

  enable_bedrock_permissions = var.enable_bedrock_permissions
  approved_model_id          = var.approved_model_id
}

module "rds" {
  source = "./modules/rds"

  name_prefix = "${var.project_name}-${var.environment}"

  database_subnet_ids = module.networking.database_subnet_ids

  database_security_group_id = module.networking.security_group_ids["database"]
}

module "secrets" {
  source = "./modules/secrets"

  name_prefix = "${var.project_name}-${var.environment}"
}

module "observability" {
  source = "./modules/observability"

  name_prefix       = "${var.project_name}-${var.environment}"
  retention_in_days = 30
}
