output "repository_arn" {
  description = "Application ECR repository ARN."
  value       = aws_ecr_repository.application.arn
}

output "repository_url" {
  description = "Application ECR repository URL."
  value       = aws_ecr_repository.application.repository_url
}

output "security_configuration" {
  description = "Registry security properties for offline tests."

  value = {
    tag_mutability = aws_ecr_repository.application.image_tag_mutability
    scan_on_push   = aws_ecr_repository.application.image_scanning_configuration[0].scan_on_push
    encryption     = aws_ecr_repository.application.encryption_configuration[0].encryption_type
    force_delete   = aws_ecr_repository.application.force_delete
  }
}
