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
  source = "./modules/iam"

  name_prefix = "${var.project_name}-${var.environment}"

  aws_region     = var.aws_region
  aws_account_id = var.aws_account_id

  repository_arn = module.ecr.repository_arn

  enable_bedrock_permissions = var.enable_bedrock_permissions
  approved_model_id          = var.approved_model_id
}
