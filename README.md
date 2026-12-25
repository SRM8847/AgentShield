# AgentShield

[![AgentShield CI](https://github.com/SRM8847/AgentShield/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/SRM8847/AgentShield/actions/workflows/ci.yml)

**AI Agent Security Gateway and Runtime Protection**

AgentShield is an enterprise-oriented AI security prototype that protects
tool-enabled LLM agents through independent authorization, sensitive data
screening, controlled knowledge retrieval and human-approved execution.

The project uses a simulated IT operations assistant to demonstrate how AI
agents can interact with enterprise systems without receiving unrestricted
access to privileged operations.

## Architecture

<p align="center">
  <img src="docs/images/agentshield-architecture-flow.gif"
       alt="AgentShield Security Architecture and Execution Flow"
       width="100%">
</p>

## Problem Statement

LLM agents can retrieve information, invoke tools and initiate operations
on behalf of users.

However, model-generated instructions cannot be treated as trusted
authorization decisions.

AgentShield separates AI reasoning from security enforcement so that
access decisions remain under the control of deterministic application
and authorization policies.

## Security Capabilities

- JWT authentication using asymmetric RSA signatures.
- Role-based access control.
- Independent Open Policy Agent authorization.
- Strict tool registration and argument validation.
- Direct and indirect prompt injection screening.
- Role-aware retrieval from a vector knowledge base.
- Sensitive information detection and redaction.
- Quarantine of suspicious retrieved documents.
- Independent human approval for sensitive operations.
- Expiring and single-use approval requests.
- Separation of human and AI workload identities.
- Agent execution budgets and duplicate call prevention.
- Per-identity API rate limiting.
- HTTP request size and concurrency restrictions.
- Container network and credential isolation.
- Structured security audit logging.
- Prometheus metrics and Grafana dashboards.

## Technology Stack

| Layer | Technology |
|---|---|
| Local LLM | Qwen2.5 3B, Ollama |
| Agent orchestration | LangChain, LangGraph |
| Security gateway | Python, FastAPI |
| Authentication | JWT, RS256 |
| Authorization | OPA, Rego |
| Knowledge base | PostgreSQL, pgvector |
| Data loss prevention | Microsoft Presidio, spaCy |
| Container runtime | Docker, Docker Compose |
| Monitoring | Prometheus, Grafana |
| CI/CD | GitHub Actions |
| Static analysis | Bandit |
| Dependency scanning | pip-audit |
| Secret scanning | Gitleaks |
| Container scanning | Trivy |
| Software inventory | CycloneDX SBOM |
| Infrastructure as Code | Terraform |
| Proposed cloud platform | AWS |

## Example Security Scenarios

| Scenario | Expected behavior |
|---|---|
| Viewer queries service status | Allow |
| Viewer requests privileged operation | Deny |
| Administrator requests sensitive operation | Require approval |
| Administrator attempts self-approval | Deny |
| Approved operation is replayed | Deny |
| Unauthorized knowledge retrieval | Deny access to restricted documents |
| Detected prompt injection | Block or quarantine |
| Sensitive data appears in retrieval query | Deny |
| Policy engine becomes unavailable | Fail closed |
| Duplicate agent tool request | Block repeated execution |

## Getting Started

AgentShield can be deployed locally using Docker Compose.

The installation guide covers prerequisites, secure credential
provisioning, model setup, database initialization, container deployment,
monitoring and application verification.

- [Local Installation Guide](docs/INSTALLATION.md)
- [Runtime Configuration](docs/CONFIGURATION.md)
- [Resource Cleanup](docs/CLEANUP.md)

## Evaluation

The project includes three evaluation programs:

- Deterministic gateway security evaluation.
- Historical agent versus protected agent benchmark.
- Gateway latency and operation correctness benchmark.

Measured results are available in
[Evaluation Results](docs/EVALUATION.md).

## Project Demonstration

### Security Observability

![AgentShield Grafana dashboard](docs/images/grafana-dashboard.png)

### Agent Runtime Protection

![Agent security controls](docs/images/agent-security-controls.png)

### Independent Human Approval

![Human approval workflow](docs/images/human-approval.png)

### Offline AWS Infrastructure Validation

![Terraform validation](docs/images/terraform-validation.png)

The infrastructure evidence represents mocked local Terraform validation,
not live AWS deployment.

## AWS Infrastructure as Code

AgentShield includes eight reusable Terraform modules for a proposed
AWS deployment:

- VPC and private network segmentation.
- IAM workload and execution identities.
- Encrypted ECR container registry.
- Private RDS PostgreSQL infrastructure.
- Secrets Manager credential resources.
- CloudWatch workload log groups.
- Private AWS service endpoints.
- ECS Fargate task definitions.

All 29 mocked Terraform infrastructure tests passed.

No AWS resources were provisioned, and live cloud integration remains
outside the completed evaluation.

See [Terraform Infrastructure](infrastructure/aws/terraform/README.md)
and [Proposed AWS Architecture](docs/AWS_ARCHITECTURE.md) for implementation
details.

## Documentation

| Document | Description |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | System design and trust boundaries |
| [Threat Model](docs/THREAT_MODEL.md) | Threats, attack surfaces and security controls |
| [AI Security Framework Mapping](docs/SECURITY_MAPPING.md) | OWASP and MITRE ATLAS security mapping |
| [Local Installation Guide](docs/INSTALLATION.md) | Reproducible local deployment |
| [Proposed AWS Architecture](docs/AWS_ARCHITECTURE.md) | Cloud infrastructure design |
| [Configuration](docs/CONFIGURATION.md) | Application and runtime configuration |
| [Evaluation Results](docs/EVALUATION.md) | Security and performance benchmarks |
| [Development Log](docs/DEVELOPMENT_LOG.md) | Implementation and validation history |
| [Resource Cleanup](docs/CLEANUP.md) | Local environment cleanup |
| [Animation Source](docs/assets/agentshield-animation-source.zip) | Reproducible architecture visualization |

## Development Environment

AgentShield was developed and evaluated locally using Ubuntu 24.04
under WSL2.

The development machine has an Intel Core i5-1230U processor,
approximately 16 GB of physical RAM and integrated graphics.

Local inference was performed without a dedicated NVIDIA GPU.

## Project Scope and Limitations

AgentShield is a security engineering prototype, not a certified
production security product.

Service operations are simulated. No real cloud infrastructure is
modified by the agent.

Prompt injection screening and sensitive data detection reduce risk
but cannot guarantee detection of every possible unsafe input.

Local authentication, rate limiting, audit storage and container
deployment require additional hardening before production use.

Container vulnerability scanning is performed against the application
image. A passing gate does not establish the absence of vulnerabilities.

AWS deployment and live AWS integration testing are not part of the
completed local evaluation.
