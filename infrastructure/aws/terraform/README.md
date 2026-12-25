# AgentShield AWS Infrastructure

Modular Terraform infrastructure for a proposed
AWS deployment of the AgentShield security gateway.

## Implementation Status

Terraform configuration has been implemented
and validated locally using mocked AWS providers.

No AWS resources have been provisioned.

The cloud workload is intentionally staged and
is not ready for live application execution.

## Infrastructure Modules

| Module | Responsibility |
|---|---|
| networking | VPC, private subnets, routing and security groups |
| iam | Separate application and execution identities |
| ecr | Immutable and encrypted application image registry |
| rds | Private PostgreSQL database infrastructure |
| secrets | Restricted database credential resources |
| observability | CloudWatch workload log groups |
| endpoints | Private AWS service connectivity |
| ecs | Fargate task definitions and staged gateway service |

## Security Design

- Private application and database subnets.
- No direct agent-to-database access.
- Separate workload and execution roles.
- Repository-scoped image retrieval permissions.
- Database credential access restricted to gateway execution.
- Encrypted RDS storage and required TLS connections.
- Immutable container image tags.
- Private AWS service endpoints.
- Restricted S3 endpoint access for ECR image layers.
- Non-root application container configuration.
- Read-only container root filesystems.
- Defined log retention.
- Database backup and deletion safeguards.

## Validation Environment

- Terraform: 1.17.3
- AWS provider: 6.75.0
- Operating system: Linux amd64 under WSL2

The selected AWS provider version and checksums
are recorded in the Terraform dependency lock file.

## Offline Validation

Initialize local modules and provider dependencies:

```bash
terraform init -backend=false -input=false
```

Verify formatting and configuration:

```bash
terraform fmt -check -recursive

terraform validate
```

Run mocked-provider tests without AWS credentials:

```bash
env \
  -u AWS_ACCESS_KEY_ID \
  -u AWS_SECRET_ACCESS_KEY \
  -u AWS_SESSION_TOKEN \
  -u AWS_PROFILE \
  -u AWS_ROLE_ARN \
  -u AWS_WEB_IDENTITY_TOKEN_FILE \
  AWS_EC2_METADATA_DISABLED=true \
  AWS_SHARED_CREDENTIALS_FILE=/dev/null \
  AWS_CONFIG_FILE=/dev/null \
  terraform test
```

## Recorded Test Results

| Test category | Passed |
|---|---:|
| Networking | 5 |
| IAM and ECR | 7 |
| Database, secrets and observability | 8 |
| ECS and private service endpoints | 9 |
| Total | 29 |

All 29 mocked tests passed.

These tests validate planned configuration properties.
They do not establish live AWS network connectivity,
IAM enforcement or successful resource creation.

## Deployment Limitations

The following work is required before AWS deployment:

- Select the actual AWS account and region.
- Validate regional service and database availability.
- Publish approved images to ECR.
- Build the OPA image containing application policies.
- Implement Bedrock inference and embedding adapters.
- Implement cloud-compatible credential delivery.
- Configure production identity federation.
- Initialize the database schema and pgvector extension.
- Provision restricted application database users.
- Populate application secret values securely.
- Validate workload filesystem permissions.
- Export application audit records to CloudWatch.
- Implement and validate the intended external ingress.

The gateway ECS service has a desired task count of zero.

The proposed public-facing load balancer remains
outside the current Terraform implementation.

The model endpoint placeholder is intentionally
non-functional until model integration exists.

## Cost and Safety

Do not run terraform apply for this demonstration.

A desired ECS task count of zero does not prevent
other cloud services from incurring charges.

RDS, VPC interface endpoints, Secrets Manager and
other resources may generate charges if deployed.

Only local initialization, formatting,
configuration validation and mocked tests
were performed for this project.
