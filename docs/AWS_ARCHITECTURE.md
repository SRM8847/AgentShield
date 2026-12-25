# Proposed AWS Deployment Architecture

## Status

Design, IAM policy templates and modular Terraform infrastructure implemented.

Terraform configuration validation and 29 mocked infrastructure tests passed.

See [Terraform Infrastructure](../infrastructure/aws/terraform/README.md) for module details, validation instructions and deployment limitations.

No AWS resources have been provisioned.
No live AWS integration has been tested.

The validated AgentShield implementation remains
the local Docker Compose deployment.

## Deployment Objectives

- Preserve independent agent authorization.
- Avoid static AWS access keys.
- Restrict workload access through dedicated IAM roles.
- Separate application and database networks.
- Centralize security evidence.
- Preserve independent human approval authority.

## Architecture

```mermaid
flowchart TD
    U[Users and Security Operators] --> I[OIDC Identity Provider]
    I --> ALB[Application Load Balancer]

    subgraph VPC[Amazon VPC]
        subgraph APP[Private Application Subnets]
            ALB --> A[ECS Agent Service]
            ALB --> G[ECS Security Gateway]

            A --> G
            G <--> O[OPA Sidecar]
        end

        subgraph DATA[Private Database Subnets]
            DB[(RDS PostgreSQL pgvector)]
        end

        G <--> DB
    end

    A --> B[Amazon Bedrock]
    G --> B

    SM[Secrets Manager] --> G

    ECR[Amazon ECR] --> A
    ECR --> G

    A --> CW[CloudWatch Logs]
    G --> CW

    CT[CloudTrail] --> AU[AWS API Audit Records]
```

## Compute Architecture

The agent and gateway would run as separate
ECS services with separate task identities.

OPA would run alongside the security gateway
as a policy decision component.

The proposed agent-facing service would require
an API wrapper around the current CLI agent.

Sensitive operations would remain controlled
through the independent approval API.

## Network Security

| Source | Destination | Required access |
|---|---|---|
| Authorized clients | Load balancer | HTTPS |
| Load balancer | Agent service | Application API port |
| Load balancer | Gateway service | Controlled approval API access |
| Agent service | Gateway service | TCP 8000 |
| Gateway service | RDS | TCP 5432 |
| Gateway service | OPA sidecar | Local task communication |
| Agent and gateway | Approved AWS service endpoints | HTTPS |

PostgreSQL would not be publicly accessible.

The agent security group would not receive
direct database connectivity.

The OPA administration interface would not
be exposed through the load balancer.

AWS service access would use private endpoints
where appropriate, with endpoint security groups
and endpoint policies.

Internal TLS requirements must be evaluated
before production deployment.

## Identity Architecture

AWS IAM identities control AWS API permissions.

AgentShield identities and OPA control
application-level operations.

IAM permissions do not replace the internal
human approval workflow.

The proposed deployment requires separate roles:

- Agent inference task role.
- Gateway embedding task role.
- Agent task execution role.
- Gateway task execution role.
- Infrastructure deployment identity.

The task execution role is responsible for
container platform operations.

Application task roles are responsible for
AWS API calls made by application code.

The model is not permitted to create IAM roles,
modify policies or assign itself privileges.

## Model Integration

The existing implementation communicates with
Ollama and uses Qwen2.5 3B for inference.

A future Bedrock integration requires a model
provider adapter and regression testing of
tool selection and response handling.

The existing security enforcement boundary
must remain independent of the model provider.

## Knowledge Base Migration

The current implementation uses 384-dimensional
All-MiniLM embeddings.

A replacement embedding model must use a
compatible database schema and vector dimensions.

If Amazon Titan Text Embeddings V2 is selected,
the document corpus must be re-embedded.

Its supported vector dimensions differ from
the current 384-dimensional schema.

Migration must verify retrieval correctness,
document permissions and DLP behavior.

Existing vectors must not be mixed with vectors
from an incompatible embedding model.

## Secret Management

Database reader and approval-writer credentials
would remain separate.

The agent would not receive either database
credential.

The gateway task execution role could retrieve
specific secrets referenced in its ECS task
definition.

The current credential file loader requires
adaptation to the chosen secret delivery method.

The production identity provider would replace
the trusted local token issuer.

## Logging and Monitoring

Application authorization and approval events
would be delivered to CloudWatch Logs.

AWS API operations would be audited separately
through CloudTrail.

CloudTrail does not replace application-level
security audit logging.

Raw prompts, credentials and sensitive retrieved
content should not be included in audit events.

## Future Infrastructure Validation

Before an AWS deployment is approved:

1. Implement and test the model provider adapter.
2. Implement enterprise identity integration.
3. Validate IAM permissions and task role boundaries.
4. Verify database and network isolation.
5. Test secret delivery and rotation.
6. Repeat the local security evaluation in AWS.
7. Test cloud-specific failure scenarios.
8. Review deployment costs and service quotas.
9. Define resource deletion and evidence retention.

## References

- ECS task roles:
  https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html

- ECS task execution roles:
  https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html

- Titan embedding models:
  https://docs.aws.amazon.com/bedrock/latest/userguide/titan-embedding-models.html
