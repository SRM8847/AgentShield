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

module "endpoints" {
  source = "./modules/endpoints"

  name_prefix = "${var.project_name}-${var.environment}"
  aws_region  = var.aws_region

  vpc_id = module.networking.vpc_id

  subnet_ids     = module.networking.application_subnet_ids
  route_table_id = module.networking.application_route_table_id

  endpoint_security_group_id = module.networking.security_group_ids["endpoints"]

  workload_security_group_ids = {
    agent   = module.networking.security_group_ids["agent"]
    gateway = module.networking.security_group_ids["gateway"]
  }

  enable_bedrock = var.enable_bedrock_permissions
}

module "ecs" {
  source = "./modules/ecs"

  name_prefix = "${var.project_name}-${var.environment}"
  aws_region  = var.aws_region

  vpc_id = module.networking.vpc_id

  application_subnet_ids = module.networking.application_subnet_ids
  security_group_ids     = module.networking.security_group_ids

  repository_url = module.ecr.repository_url

  task_role_arns      = module.iam.task_role_arns
  execution_role_arns = module.iam.execution_role_arns

  log_group_names = module.observability.log_group_names

  database_address = module.rds.database_address
  database_port    = module.rds.database_port

  secret_arns = module.secrets.secret_arns

  depends_on = [
    module.endpoints
  ]
}
