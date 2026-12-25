resource "aws_db_subnet_group" "this" {
  name       = "${var.name_prefix}-db-subnets"
  subnet_ids = var.database_subnet_ids

  tags = {
    Name = "${var.name_prefix}-db-subnets"
  }
}

resource "aws_db_parameter_group" "postgres" {
  name   = "${var.name_prefix}-postgres16"
  family = "postgres16"

  parameter {
    name         = "rds.force_ssl"
    value        = "1"
    apply_method = "immediate"
  }
}

resource "aws_db_instance" "this" {
  identifier = "${var.name_prefix}-postgres"

  engine         = "postgres"
  engine_version = "16"
  instance_class = var.instance_class

  db_name  = "agentshield"
  username = "agentshield_admin"

  manage_master_user_password = true

  allocated_storage     = 20
  max_allocated_storage = 100
  storage_type          = "gp3"
  storage_encrypted     = true

  port = 5432

  db_subnet_group_name = aws_db_subnet_group.this.name

  parameter_group_name = aws_db_parameter_group.postgres.name

  vpc_security_group_ids = [
    var.database_security_group_id
  ]

  publicly_accessible = false
  multi_az            = var.multi_az

  backup_retention_period = 7
  copy_tags_to_snapshot   = true

  deletion_protection = true

  skip_final_snapshot       = false
  final_snapshot_identifier = "${var.name_prefix}-postgres-final"

  auto_minor_version_upgrade = true
  apply_immediately          = false

  tags = {
    Name      = "${var.name_prefix}-postgres"
    Component = "knowledge-and-approval-database"
  }
}
