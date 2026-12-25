resource "aws_ecr_repository" "application" {
  name                 = "${var.name_prefix}-app"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = false

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "AES256"
  }

  tags = {
    Name      = "${var.name_prefix}-app"
    Component = "container-registry"
  }
}
