# AgentShield Infrastructure Cleanup

## Objective

Remove project-related runtime infrastructure after
development is complete while preserving the source
code, documentation and Git repository.

## Infrastructure Inventory

| Component | Installation method | Cleanup status |
|---|---|---|
| Native Docker Engine | APT | Pending |
| Docker CLI | APT | Pending |
| containerd.io | APT | Pending |
| Docker Compose plugin | APT | Pending |
| Docker Buildx plugin | APT | Pending |
| Docker APT repository | APT configuration | Pending |
| Docker signing key | System keyring | Pending |
| Ollama | Docker container (planned) | Pending |
| Qwen 2.5 3B model | Docker volume (planned) | Pending |

## Resources to Track

- Docker containers
- Docker images
- Docker networks
- Docker volumes
- Downloaded LLM models
- Python virtual environments
- Project-generated databases and logs
- Exposed ports
- System services
- Additional project-specific packages

## Cleanup Order

1. Preserve source code and documentation.
2. Export required evaluation results and reports.
3. Back up any required database or audit records.
4. Stop AgentShield services.
5. Remove project containers and networks.
6. Remove project volumes after backup verification.
7. Remove unused project-specific images.
8. Remove project virtual environments.
9. Uninstall native Docker Engine from Ubuntu.
10. Remove Docker repository configuration and keys.
11. Verify resource removal and available storage.

## Safety Rules

- Do not uninstall or unregister Ubuntu WSL.
- Do not remove Windows Docker Desktop.
- Preserve the AgentShield Git repository.
- Do not delete unrelated containers or volumes.
- Do not remove shared packages without verification.
- Do not execute system-wide Docker prune commands blindly.
- Confirm destructive cleanup before execution.

## Phase 2 - Resources Created

| Resource | Identifier |
|---|---|
| Compose project | agentshield |
| Container | agentshield-ollama |
| Docker image | ollama/ollama:latest |
| Docker volume | agentshield_ollama_data |
| LLM model | qwen2.5:3b |
| Local port | 11434 |

Measured image storage: 8.653 GB.
Measured model volume storage: 1.93 GB.

Ollama is containerized. There is no native Ollama
installation to uninstall separately.

Preserve project documentation and configuration
before removing these runtime resources.

## Phase 3 - Python Development Resources

| Resource | Location |
|---|---|
| Python virtual environment | .venv/ |
| Python packages | Installed inside .venv/ |
| Dependency manifest | requirements.txt |
| Resolved dependencies | requirements.lock.txt |

The virtual environment can be removed after project
completion. Preserve both dependency files so the
environment can be recreated later.

No global Python packages should be removed without
checking whether other applications depend on them.

## Phase 5 - API Gateway Resources

| Component | Installation / Runtime |
|---|---|
| FastAPI | Project virtual environment |
| Uvicorn | Project virtual environment |
| HTTPX | Project virtual environment |
| Gateway process | Uvicorn |
| Gateway port | localhost:8000 |

Stop Uvicorn before removing the Python virtual
environment.

No additional system-wide services were installed
during this phase.

## Phase 6 - Authentication Resources

| Resource | Location |
|---|---|
| PyJWT and cryptography dependencies | .venv/ |
| Private RSA signing key | ~/.config/agentshield/jwt-private.pem |
| Public RSA verification key | ~/.config/agentshield/jwt-public.pem |
| Runtime Bearer token | AGENTSHIELD_TOKEN environment variable |

The private key must never be committed to the repository.

After completing the project, unset the runtime token
and remove the project-specific key directory after
confirming that no required deployment depends on it.

Generate fresh keys when recreating the environment.

## Phase 7A - OPA Infrastructure

| Resource | Identifier |
|---|---|
| Docker container | agentshield-opa |
| Docker image | openpolicyagent/opa |
| Exposed port | localhost:8181 |
| Policy mount | ./policies:/policies:ro |

OPA runs entirely inside Docker. No native OPA binary
or additional system package was installed.

Remove the OPA container and unused image during final
infrastructure cleanup.

Preserve all Rego policy files and policy tests as
part of the project source code.

## Phase 8A - Knowledge Base Infrastructure

| Resource | Identifier / Location |
|---|---|
| PostgreSQL container | agentshield-postgres |
| PostgreSQL image | pgvector/pgvector:pg16 |
| Persistent volume | agentshield_postgres_data |
| PostgreSQL host port | localhost:55432 |
| Embedding model | all-minilm:l6-v2 |
| Embedding storage | agentshield_ollama_data |
| Administrator password | Project .env file |
| Reader password | ~/.config/agentshield/db-reader-password |
| Python dependencies | .venv/ |

PostgreSQL and its stored data should be removed only
after exporting any required reports and audit records.

Preserve the synthetic document dataset, ingestion
script, dependency manifests and Compose configuration.

Never commit database credentials.

## Phase 10A - Data Leakage Prevention Resources

| Component | Installation location |
|---|---|
| presidio-analyzer | .venv/ |
| presidio-anonymizer | .venv/ |
| spaCy | .venv/ |
| en_core_web_sm | .venv/ |

All DLP dependencies are installed inside the project
virtual environment.

Removing the virtual environment during final cleanup
will remove these installed libraries and NLP model.

Preserve the dependency manifests and DLP source code.

## Phase 11A - Approval Persistence

| Resource | Location |
|---|---|
| Approval database table | PostgreSQL approvals |
| Database role | agentshield_approval_writer |
| Approval database password | ~/.config/agentshield/db-approval-password |

Approval data uses the existing PostgreSQL volume.
No new Docker service or Python dependency was required.

The approval database role and table will be removed
with the project PostgreSQL data volume during cleanup.

Remove the dedicated database password after confirming
that approval data has been exported or is no longer required.

Preserve the migration files and application source.

## Phase 13A - Local Security Audit Logs

| Resource | Location |
|---|---|
| Audit log directory | ~/.local/state/agentshield/ |
| Gateway audit log | audit-gateway.jsonl |
| Agent audit log | audit-agent.jsonl |
| Rotated backups | audit-*.jsonl.1 through .3 |

The audit logs are stored outside the Git repository.

Before final cleanup, preserve any sanitized evidence
required for project documentation or demonstrations.

Remove the project-specific audit directory only
after the project is complete and the required
evidence has been exported.

## Phase 14A - Prometheus Python Instrumentation

The prometheus-client dependency was installed in
the project's Python virtual environment if required.

It will be removed when the project virtual
environment is deleted.

Preserve requirements.txt and requirements.lock.txt
to allow the monitoring stack to be recreated.

No additional Docker resources were provisioned
during this phase.

## Phase 14B - Monitoring Infrastructure

| Resource | Location or name |
|---|---|
| Monitoring Compose project | agentshield-monitoring |
| Compose configuration | compose.monitoring.yaml |
| Prometheus container | agentshield-prometheus |
| Grafana container | agentshield-grafana |
| Prometheus image | Pinned digest in compose.monitoring.yaml |
| Grafana image | Pinned digest in compose.monitoring.yaml |
| Prometheus volume | agentshield_prometheus_data |
| Grafana volume | agentshield_grafana_data |
| Grafana environment file | ~/.config/agentshield/grafana.env |
| Prometheus port | 127.0.0.1:9090 |
| Grafana port | 127.0.0.1:3000 |

The monitoring stack can be stopped independently
of the core application services.

At final cleanup, export required dashboards and
monitoring evidence before removing the monitoring
containers and their named volumes.

Preserve the Compose file and provisioning
configuration in the Git repository.

Delete the external Grafana credential file only
after the monitoring environment is no longer needed.

Remove monitoring images only after confirming that
no other projects depend on them.

## Phase 15B - Application Container Image

| Resource | Location or name |
|---|---|
| Application image | agentshield-app:dev |
| Python base image | Digest recorded in Dockerfile |
| Docker build cache | Generated during application build |
| Dockerfile | Dockerfile |
| Offline image smoke test | scripts/smoke_container.sh |

Temporary smoke-test containers are automatically
removed after execution.

At final cleanup, remove the application image
and unused Python base image only after checking
that no other projects depend on them.

Review Docker build cache usage before pruning.
Avoid indiscriminately deleting unrelated images,
containers or volumes.

Preserve the Dockerfile, dependency manifests and
smoke-test script in the Git repository.

## Phase 15C - Application Runtime Containers

| Resource | Name or location |
|---|---|
| Runtime Compose configuration | compose.runtime.yaml |
| Gateway container | agentshield-gateway |
| Temporary agent containers | Removed automatically after use |
| Internal agent network | agentshield_agent_network |
| Gateway audit directory | ~/.local/state/agentshield/container-gateway |
| Agent audit directory | ~/.local/state/agentshield/container-agent |
| Gateway host port | 127.0.0.1:8000 |

Manage the complete application using compose.yaml
together with compose.runtime.yaml.

Preserve existing PostgreSQL and Ollama volumes during
development migrations.

At final cleanup, stop the application and monitoring
projects before deleting their dedicated resources.

Export required audit evidence before removing the
container-specific audit directories.

No additional persistent credential files were created.

## Phase 17A - Continuous Integration Resources

| Resource | Location |
|---|---|
| CI application image | agentshield-app:ci |
| Additional Docker build cache | Docker-managed |
| GitHub Actions workflow | .github/workflows/ci.yml |
| Offline regression runner | scripts/ci_offline.sh |
| Dependabot configuration | .github/dependabot.yml |

The local CI image and project-related Docker build
cache can be removed during final cleanup.

Temporary test containers are automatically removed
after execution.

Preserve GitHub Actions workflows, test scripts and
Dependabot configuration as part of the repository.

No permanent CI service was installed on WSL.

## Phase 17B - Temporary Database Integration Resources

| Resource | Cleanup |
|---|---|
| agentshield-ci-db-* containers | Automatically removed by CI runner |
| CI database storage | Temporary in-memory storage |
| CI database credentials | Generated per execution |
| CI application test containers | Automatically removed |
| Integration test runner | Preserve in repository |

Temporary CI containers can be identified using the
agentshield.environment=ci Docker label.

No additional persistent database volumes are required.

The original development database remains independent
of CI integration testing.

## Phase 17C and 17D - Python Security Tooling

| Resource | Location |
|---|---|
| Security virtual environment | .venv-security/ |
| Locally generated scan reports | security/reports/ |
| Security dependency manifest | requirements.security.txt |
| Resolved scanner dependencies | requirements.security.lock.txt |
| Security runner | scripts/ci_python_security.sh |

The security virtual environment can be deleted
after development and final verification.

Preserve the dependency files, security runner
and CI workflow for reproducible checks.

Review and export any required scanner evidence
before removing locally generated reports.

Security tools were not installed globally or
inside the application virtual environment.

## Phase 17E to 17G - Security Scanner Resources

| Resource | Cleanup |
|---|---|
| Gitleaks container image | Remove project scanner image after completion |
| Trivy container image | Remove project scanner image after completion |
| Trivy database cache | security/cache/trivy/ |
| Raw scanner reports | security/reports/ |
| Temporary Git clone | Automatically removed |
| Temporary image archive | Automatically removed |
| Scanner image references | Preserve in repository |
| Scanner scripts | Preserve in repository |

Export reviewed security reports and the final SBOM
before removing generated security resources.

Scanner containers are started temporarily with
automatic removal and are not permanent services.

## Phase 18 - Evidence Preservation

Before removing the local development environment,
preserve the following project resources:

- Application source code and Git history.
- Dockerfiles and Compose configurations.
- Python dependency manifests and lock files.
- Database migrations and synthetic source documents.
- Security policies and automated tests.
- Evaluation reports and benchmark results.
- Reviewed security scanner summaries.
- Reviewed CycloneDX SBOM.
- Architecture and configuration documentation.
- Grafana dashboard and Prometheus alert definitions.

Temporary scanner reports, development containers,
model weights and virtual environments may be removed
after successful project publication and verification.

Actual credentials, private signing keys and
authentication tokens must not be published.

## Phase 20 - Bootstrap Resources

The bootstrap utility creates the existing project
configuration paths under the user's home directory.

No additional persistent services are required.

Temporary bootstrap validation directories are
automatically removed when the test exits.

Preserve scripts/bootstrap_local.py and
docs/INSTALLATION.md so the required local credentials
and directories can be regenerated after cleanup.

## Phase 21 - AWS Architecture Resources

The AWS phase introduced documentation and
local IAM policy templates only.

No AWS infrastructure was provisioned.

No AWS resources require deletion as a result
of this phase.

Preserve the infrastructure/aws directory
and AWS architecture documentation.

## Phase 21 - AWS Architecture Resources

The AWS phase introduced documentation and
local IAM policy templates only.

No AWS infrastructure was provisioned.

No AWS resources require deletion as a result
of this phase.

Preserve the infrastructure/aws directory
and AWS architecture documentation.

## Terraform Development Resources

| Resource | Location |
|---|---|
| Terraform package | Installed through APT |
| HashiCorp repository | /etc/apt/sources.list.d/hashicorp.list |
| HashiCorp signing key | /usr/share/keyrings/hashicorp-archive-keyring.gpg |
| Terraform provider files | infrastructure/aws/terraform/.terraform/ |
| Provider lock file | infrastructure/aws/terraform/.terraform.lock.hcl |

Terraform provider initialization consumed
approximately 777 MB of local storage.

Remove Terraform and downloaded provider files
after completion if they are no longer needed.

Preserve Terraform source files, tests and
the provider lock file.

Do not remove shared HashiCorp repository
configuration if other installed tools require it.

No AWS resources were created.
