module "networking" {
  source = "./modules/networking"

  name_prefix = "${var.project_name}-${var.environment}"

  vpc_cidr           = var.vpc_cidr
  availability_zones = var.availability_zones
}
