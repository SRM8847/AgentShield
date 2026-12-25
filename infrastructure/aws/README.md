# AWS Deployment Design

This directory contains reusable IAM policy
templates for a proposed AgentShield cloud deployment.

These files are not connected to the active
local implementation.

## Policy Templates

| File | Intended use |
|---|---|
| iam/ecs-task-trust.json | ECS task and task execution role trust |
| iam/agent-model-policy.json | Agent reasoning model access |
| iam/gateway-embedding-policy.json | Gateway embedding access |
| iam/gateway-execution-secrets-policy.json | Gateway execution role secret delivery |

## Required Placeholders

- __AWS_ACCOUNT_ID__
- __AWS_REGION__
- __APPROVED_MODEL_ID__
- __READER_SECRET_ARN__
- __APPROVAL_SECRET_ARN__

The placeholders must be replaced during future
infrastructure provisioning.

They are not IAM runtime policy variables.

## Security Design

Application permissions and ECS execution permissions
must be configured on separate roles.

Do not attach all policy templates to every workload.

The agent must not receive database secrets.

The gateway execution role should retrieve only
the secrets referenced in its task definition.

Customer-managed KMS encryption may require
an additional scoped kms:Decrypt permission.

Model inference profiles may require additional
explicit model and profile permissions.

These templates grant no permissions for
infrastructure mutation or IAM administration.

## Current Validation Scope

Only local JSON syntax and structural validation
are performed.

AWS IAM Access Analyzer validation, permission
simulation and live invocation testing remain
pending.

No Terraform apply, CloudFormation deployment,
AWS CLI resource operation or live AWS test
is part of this phase.

See docs/AWS_ARCHITECTURE.md for the complete
proposed architecture.


## Terraform Infrastructure

The terraform directory contains eight reusable
infrastructure modules covering networking, IAM,
ECR, RDS, secrets, observability, private service
endpoints and ECS.

Terraform configuration validation and all
29 mocked infrastructure tests passed.

See [Terraform Documentation](terraform/README.md)
for validation instructions and deployment limitations.

No live AWS resources have been deployed.
