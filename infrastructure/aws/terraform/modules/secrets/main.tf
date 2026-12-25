locals {
  database_credentials = {
    reader   = "Document retrieval database credentials"
    approval = "Restricted approval writer credentials"
  }
}

resource "aws_secretsmanager_secret" "database" {
  for_each = local.database_credentials

  name        = "${var.name_prefix}/database/${each.key}"
  description = each.value

  recovery_window_in_days = 30

  tags = {
    Component = "database-credentials"
    Role      = each.key
  }
}
