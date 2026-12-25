# AgentShield Development Journal

## Project Objective

Build a reusable, cloud-agnostic security gateway that
controls AI agent interactions with external tools and
protects against unauthorized actions and data leakage.

## Development Approach

We are building the project incrementally. Each component
will be implemented and validated before introducing
additional complexity.

The goal is to understand the engineering decisions,
not simply integrate multiple technologies.

## Phase 1 - Development Environment

### What I did

Configured Ubuntu 24.04 LTS running on WSL2 as the
development environment.

Installed the required development packages, Docker
Engine and Docker Compose.

### Why I chose this approach

WSL2 provides a Linux development environment without
the additional overhead of a traditional virtual machine.

Docker allows individual project components to remain
isolated and makes the environment reproducible.

### Hardware Constraints

- Host RAM: 16 GB
- WSL RAM: approximately 7.6 GiB
- CPU: Intel Core i5-1230U
- GPU: Intel Iris Xe

A lightweight local LLM will be used to avoid excessive
memory consumption and paid model APIs.

### Decisions

- Use Docker Compose instead of Kubernetes initially.
- Use CPU-based LLM inference.
- Avoid provisioning real AWS infrastructure.
- Use simulated tools during development.
- Perform comprehensive security evaluation after the
  core gateway is implemented.

### Status

Environment setup completed, as reported by developer.

## Phase 2 - Local LLM Deployment

Deployed Ollama as a Docker container using Docker Compose.

The API is bound to localhost to avoid unnecessary
network exposure. Model files are stored in a dedicated
persistent Docker volume.

Selected Qwen 2.5 3B because the development machine
has limited RAM and no dedicated NVIDIA GPU.

### Validation Results

- Ollama API successfully responded to a test prompt.
- Container memory consumption: 2.135 GiB.
- Available WSL memory: 4.8 GiB.
- Docker image storage: 8.653 GB.
- Model volume storage: 1.93 GB.

The measurements were acceptable, so I decided to retain
the existing WSL memory configuration.

CPU performance will be measured during active inference
in a later evaluation phase.

Status: Completed.

## Phase 3 - Initial AI Agent

Integrated LangChain and LangGraph with the local Ollama
model to create a tool-enabled AI agent.

The workflow allows the model to decide whether a request
requires a tool. LangGraph manages the message state and
returns tool results to the model.

I intentionally started with a harmless simulated service
status function rather than giving the model access to
real infrastructure.

### Validation

1. General conversation completed without calling a tool.
2. The payment API correctly returned degraded status.
3. The inventory service correctly returned unavailable.
4. An unknown billing service was handled correctly.

All four initial functional tests passed.

### Security Limitations

The agent currently uses direct tool execution. It has
no independent authentication, authorization or approval
mechanism.

The next phase introduces a central tool registry and
schema validation to establish a controlled execution path.

Status: Completed.

## Phase 4 - Controlled Tool Registry

Replaced the default LangGraph ToolNode with a custom
execution node and centralized tool registry.

Each tool now has a defined input schema, required
permission, risk classification and approval requirement.

Pydantic performs independent argument validation before
the requested function is executed.

### Validation Results

- Eight registry unit tests passed.
- Payment API status retrieval passed.
- Service listing passed.
- Simulated authentication service restart passed.

### Engineering Decision

The registry centralizes tool definitions and execution.
This provides a consistent location for introducing
authorization and security controls.

### Current Limitation

Permissions and approval requirements are currently
metadata. They are not yet enforced.

The next phase introduces a FastAPI gateway to separate
the agent's execution workflow from the tool backend.

Status: Completed.

## Phase 5 - FastAPI Security Gateway

Separated the AI agent from the tool execution path
using a local FastAPI gateway.

The agent now obtains tool definitions through HTTP
and forwards execution requests to the gateway.

Implemented request validation, tool allowlisting,
temporary high-risk restrictions and fail-closed
behavior when the gateway is unavailable.

### Validation Results

- All 15 unit tests passed.
- Gateway health check passed.
- Service status retrieval passed.
- Service listing passed.
- High-risk restart request was denied.
- Direct API request returned HTTP 403.

### Troubleshooting Note

The cp -n command produced a non-fatal portability
warning. Future no-overwrite copy operations on this
Ubuntu environment will use cp --update=none.

### Current Limitations

The gateway does not yet authenticate callers.
The agent and gateway also share the same local operating
system environment.

The next phase introduces signed JWT authentication
and server-side role-based authorization.

Status: Completed.

## Phase 6 - JWT Authentication and RBAC

Implemented asymmetric JWT authentication using RS256
and server-side role-based access control.

The local development issuer signs short-lived tokens,
while the gateway verifies token signatures and claims.

### Validation Results

- All 26 automated tests passed.
- Missing and invalid tokens were rejected.
- Expired and incorrectly signed tokens were rejected.
- Viewer read operations were authorized.
- Viewer restart operations were denied.
- Administrator read operations returned HTTP 200.
- Administrator restart operations remained blocked
  until approval enforcement is implemented.
- User-supplied role claims could not override RBAC.

### Known Issue

The agent occasionally produced an empty response even
though the gateway successfully processed the equivalent
authenticated API request.

The model response and workflow require further debugging.

### Security Considerations

Private signing keys are stored outside the Git
repository with restricted filesystem permissions.

Status: Gateway authentication and authorization
validated. Agent response handling investigation pending.

### Phase 6 - Response Handling Improvement

Investigated an earlier silent agent response.

Diagnostic execution confirmed successful tool selection,
authenticated gateway communication, tool execution and
final response generation.

The original silent failure could not be reproduced.
Its exact root cause remains unconfirmed.

Added an independent response validation module to
prevent empty or incomplete model responses from
silently terminating the application.

Automatic workflow retries were intentionally avoided
because they could repeat sensitive tool operations.

Added seven automated response validation tests.

## Phase 7A - Policy Engine Deployment

Deployed Open Policy Agent 1.23.3 as an independent
Docker service.

Created Rego policies for role-based authorization
and administrative API protection.

### Validation Results

- All 33 existing Python tests passed.
- All 10 Rego tests passed.
- OPA management API returned HTTP 401.
- OPA idle memory consumption was 16.16 MiB.

### Engineering Decision

Separated policy definitions from application code
to make authorization easier to maintain and test.

Pinned the OPA Docker image using its verified digest
to improve deployment reproducibility.

Status: Completed.

## Phase 8A - Knowledge Base Infrastructure

Introduced PostgreSQL with pgvector to support document
retrieval and future persistent security records.

Selected a lightweight embedding model to remain within
the available WSL memory budget.

Created a fictional enterprise knowledge base containing
general operational documents and an administrator-only
document.

Stored document embeddings alongside access control
metadata.

Separated database administration from the read-only
application role to reduce unnecessary privileges.

Document-level authorization will be implemented before
connecting this knowledge base to the AI agent.

## Phase 8B - Identity-Aware Secure Retrieval

Implemented document retrieval using vector similarity
search and role-based document access metadata.

The gateway passes authenticated identity context
directly to the retrieval handler. Identity values
cannot be supplied through LLM-generated arguments.

Document access filtering is applied inside the SQL query
prior to producing ranked retrieval results.

Added deterministic security tests using the embedding
of the restricted document to verify that unauthorized
callers cannot retrieve it even with an exact vector match.

Retrieved documents are marked as untrusted reference
data before being returned to the model.

The application uses a read-only database role.
Document filtering is enforced by trusted gateway code;
the database reader itself is not isolated per user.

Full prompt injection screening is planned for the
next development phase.

### Phase 8B - Tool Argument Reliability

During end-to-end RAG testing, the local model generated
a structured object instead of an integer for the
document retrieval limit.

Strict schema validation correctly rejected the
malformed requests, but the model repeatedly attempted
the same invalid operation.

Separated the model-facing tool schema from the full
execution schema to reduce unnecessary complexity for
the local LLM.

Preserved strict gateway validation and introduced a
bounded invalid-argument retry policy.

Added three regression tests covering schema exposure,
malformed arguments and deterministic retry termination.

The document access control tests remained successful.

## Phase 9 - Prompt Injection Screening

Introduced a lightweight, deterministic guardrails
module with text normalization and suspicious
instruction classification.

Implemented screening at three boundaries:

1. User prompts before model invocation.
2. Retrieval queries at the API gateway.
3. Retrieved document titles and content before
   returning them to the model.

Suspicious documents are excluded from retrieval
results, while document identifiers and rule names
remain available for future monitoring.

### Engineering Decision

Rule-based screening was selected initially to reduce
resource requirements and provide explainable decisions.

The detector is not considered a complete security
boundary. Authorization, document ACLs and controlled
tool execution independently restrict agent behavior.

Comprehensive adversarial evaluation will be performed
during the final security testing phase.

### Phase 9 - Document Screening Bug Fix

Initial testing revealed that prompt injection screening
successfully detected suspicious document titles but
missed a suspicious pattern in document content.

Corrected the document title and content separator to
ensure proper text normalization and pattern matching.

Added a regression test covering instructions that span
the boundary between document titles and content.

The incident reinforced the importance of testing every
untrusted input boundary independently.

## Phase 10A - Sensitive Information Detection

Implemented a reusable data leakage prevention module
using Microsoft Presidio and custom secret recognizers.

Selected a lightweight spaCy NLP model to reduce
resource consumption on the development laptop.

Combined PII findings and credential detection spans
before anonymization to avoid partially redacting
overlapping sensitive information.

The module returns redacted text and detection metadata
without returning the original sensitive values.

Added automated tests using fictional email addresses,
test payment data and synthetic credentials.

The DLP engine will be integrated into the AI agent
and security gateway in the next development phase.

## Phase 10B - End-to-End DLP Enforcement

Integrated sensitive information detection into the
agent input and output processing pipeline.

Added independent DLP screening for retrieval queries
at the FastAPI gateway.

Authorized documents are now screened and redacted before
their contents are returned to the agent.

Removed raw tool arguments from normal CLI debugging
output to reduce unnecessary exposure.

Implemented fail-closed behavior when the DLP engine
cannot complete its screening operation.

Authorization and DLP remain separate security controls:
an authorized identity may retrieve a document without
necessarily receiving all its sensitive information.

The current recognizers cover selected information
categories and do not guarantee complete leakage prevention.

## Phase 11A - Persistent Approval Store

Implemented a PostgreSQL-backed approval lifecycle
for sensitive simulated operations.

Created a dedicated database identity with restricted
column-level update permissions.

Bound each approval to its requester, tool name,
operation arguments and expiration time.

Used atomic database updates to enforce single-use
approval consumption and prevent self-approval.

Approval requests remain unusable after expiration.
Denied and consumed requests cannot be reused.

Introduced transaction-isolated integration tests
that roll back test approval records.

The approval repository is not exposed to the AI agent.
Authentication, independent approver authorization and
FastAPI integration will be implemented in Phase 11B.

## Phase 11B.1 - Approval Authorization Policies

Added an independent approver identity to separate
administrative operations from approval decisions.

Extended the OPA authorization model with explicit
actions for requesting, reviewing, deciding and
executing approved operations.

Kept the existing tool authorization behavior intact
while developing the approval workflow.

Approval execution requires both current policy
authorization and independent database validation.
An OPA allow decision alone does not grant execution.

The current gateway continues to block privileged
operations until approval endpoint integration is complete.

Added 17 Rego tests and three Python policy client tests.

The local identity issuer remains a development
simulation rather than a production identity provider.

## Phase 11B.2 - Human Approval API

Implemented a dedicated FastAPI router for the
human approval workflow.

Administrators can request and execute approved
operations. Independent approvers are responsible
for reviewing and deciding on those requests.

Approval execution uses the stored operation
arguments rather than new request arguments.

Current authorization is checked before atomic
approval consumption. Failed or unavailable
security dependencies prevent execution.

Approval consumption occurs before tool execution
to prevent replay. Failed executions are not
automatically retried.

Added 15 automated approval API tests, alongside
live testing against PostgreSQL and OPA.

All privileged operations remain simulated.
No real production or AWS resources were modified.

## Phase 11B.2 - Human Approval API

Implemented a dedicated FastAPI router for the
human approval workflow.

Administrators can request and execute approved
operations. Independent approvers are responsible
for reviewing and deciding on those requests.

Approval execution uses the stored operation
arguments rather than new request arguments.

Current authorization is checked before atomic
approval consumption. Failed or unavailable
security dependencies prevent execution.

Approval consumption occurs before tool execution
to prevent replay. Failed executions are not
automatically retried.

Added 15 automated approval API tests, alongside
live testing against PostgreSQL and OPA.

All privileged operations remain simulated.
No real production or AWS resources were modified.

## Phase 11B.3 - Agent Approval Integration

Connected sensitive agent tool requests to the
dedicated approval creation endpoint.

The agent can request approval but cannot approve
requests or execute approved operations.

Added validation for gateway approval responses,
including approval identifiers and pending status.

Implemented deterministic workflow termination
after an approval request. Subsequent calls in
the same tool batch are blocked.

Approval status is reported directly from validated
gateway data rather than generated by the model.

Automatic retries are avoided because a timed-out
request may already have created an approval record.

Added 12 automated tests covering approval routing,
response validation, failure handling and graph
termination.

The existing direct execution endpoint continues
to reject sensitive operations requiring approval.

### Phase 11B - Approval Boundary Follow-up

Identified a response-handling edge case involving
multiple restart requests within a single tool batch.

Duplicate requests were already blocked, but the
response handler could report an incorrect outcome.

Updated the handler to preserve the first valid
pending approval while ignoring subsequent blocked
requests.

Added a regression test covering this behavior.

## Phase 12A - Agent Runtime Execution Budgets

Introduced centralized runtime configuration for
model invocations, remote tool requests, prompt
size and LangGraph recursion.

Tool budgets are checked before remote invocation,
including requests generated in the same model batch.

Runtime limits are evaluated within the current
agent turn. Existing human approval boundaries
remain effective.

Added automated tests simulating a runaway agent
that continuously requests additional tool calls.

The limits prevent further model or tool invocations
once their respective budget is exhausted.

These are agent-side controls. They do not replace
server-side rate limiting, request size enforcement
or execution timeout management.

Initial limits were selected for the local
CPU-based development environment.

Added nine automated runtime protection tests.

## Phase 12B - Server-Side Rate Limiting

Implemented a thread-safe sliding window rate limiter
for authenticated gateway requests.

Applied a shared per-identity request limit alongside
separate endpoint category limits.

Protected tool execution, tool discovery, approval
creation, approval review and approval decisions.

Rate limit violations return HTTP 429 with a
Retry-After response header.

The agent stops after receiving rate limit errors
rather than automatically retrying requests.

Added automated tests for window expiry, identity
isolation, concurrent requests and API enforcement.

The current in-memory implementation is intended for
a single gateway process. Distributed deployments
would require coordinated rate limit state.

Added 13 automated rate limiting tests.

## Phase 12C - HTTP Resource Protection

Added ASGI middleware to enforce bounded HTTP request
body sizes before application processing.

The middleware validates declared content length and
the actual body received, including chunked requests.

Implemented a bounded concurrency mechanism for
in-flight gateway requests.

Slow request body reception is rejected with HTTP 408.
Excessive request size returns HTTP 413, while exhausted
concurrency capacity returns HTTP 503.

Configured an explicit Ollama HTTP transport timeout
and controlled handling of model transport failures.

The HTTP timeout does not guarantee cancellation of
computation already executing within Ollama.

Concurrency limits are local to the gateway process.
Production deployments would require coordinated
limits at the infrastructure level.

Added 12 automated resource protection tests.

## Phase 12D - Duplicate Operation Protection

Implemented deterministic operation fingerprinting
using canonical JSON and SHA-256.

Fingerprints include the registered tool name and
its supplied arguments.

Repeated operations within the current agent turn
are blocked before reaching the gateway.

The agent stops when a duplicate operation is
detected. Remaining calls in the same batch are
also prevented from execution.

Fingerprints are not exposed to the language model
or written to persistent logs.

The original runtime budget tests were updated to
use distinct simulated operations so that they
continue testing their intended security controls.

This protection is invocation-scoped duplicate
suppression rather than distributed idempotency.
It does not prevent equivalent requests from
independent clients or later user turns.

Added 11 automated duplicate protection tests.

## Phase 13A - Structured Security Audit Logging

Introduced structured JSONL audit logging for the
gateway and agent components.

Audit records contain allowlisted fields rather than
raw prompts, tool arguments or document contents.

The gateway generates a unique request correlation
identifier for each HTTP request.

Authenticated identities are recorded after JWT
verification. Unauthenticated requests do not receive
a verified identity.

Runtime telemetry captures duplicate operations,
blocked prompts and tool outcomes.

Audit files use restricted permissions and local
rotation to limit disk consumption.

Logging is best-effort in this implementation.
Failure to write an audit event does not authorize
an otherwise prohibited operation.

Local logs are not tamper-proof, and file rotation
assumes controlled single-writer behavior.

Added ten automated audit logging tests.

## Phase 13B - Security Decision and Approval Auditing

Extended structured audit logging to capture
authentication outcomes, gateway authorization
decisions and security screening violations.

Added rate limit and HTTP resource protection events.

Recorded approval creation, review, human decisions,
atomic consumption and final execution outcomes.

Approval identifiers provide correlation across
separate requests belonging to the same workflow.

Individual request identifiers remain independently
generated by the gateway.

Raw prompts, credentials and tool arguments remain
excluded from the audit records.

Added ten automated tests covering decision events,
security violations and approval lifecycle auditing.

The local audit records provide development evidence
but do not constitute immutable or compliance-certified
audit storage.

## Phase 14A - Prometheus Instrumentation

Introduced Prometheus instrumentation for the
AgentShield gateway.

The existing sanitized security event pipeline now
updates counters and request latency histograms.

Metrics cover HTTP requests, security decisions,
approval activity and registered tool execution.

Request IDs, approval IDs, user identities and raw
tool arguments are excluded from metric labels.

Metrics scraping is excluded from ordinary HTTP
audit records to prevent monitoring traffic
from distorting request statistics.

The metrics endpoint is restricted to the local
development environment through the gateway's
loopback binding.

Gateway metrics remain process-local and reset
when the process restarts.

Agent-only CLI events remain available through
audit logs rather than the gateway metrics.

Added nine automated metrics tests.

## Phase 14B - Monitoring Infrastructure

Deployed Prometheus and Grafana as a separate
Docker Compose project.

Pinned monitoring container images by immutable
digest and configured resource limits appropriate
for the local WSL development environment.

Prometheus scrapes the AgentShield gateway every
15 seconds.

Grafana's Prometheus data source is provisioned
through version-controlled configuration.

Monitoring services use host networking with
explicit loopback-only HTTP bindings.

The Grafana administrator credential is stored
outside the source repository with restricted
file permissions.

Host networking is a local development trade-off
and provides less network isolation than separate
container networks.

No AWS infrastructure was provisioned.

## Phase 14C - Dashboards and Alerting as Code

Created a reproducible Grafana dashboard generator
and version-controlled dashboard JSON.

The dashboard exposes gateway availability,
request throughput, HTTP response status, P95
latency, security denials, tool outcomes and
human approval activity.

Added seven Prometheus security and operational
alert rules.

Implemented rule tests using synthetic time-series
data to verify outage detection and sensitive
data violation alert behavior.

Dashboard and alert configurations are provisioned
automatically from repository files.

Metrics remain process-local counters collected
by Prometheus. Counter-based increase queries
require sufficient collected samples.

The alert thresholds are initial development
settings and have not been calibrated using
production traffic.

Alert evaluation is enabled, but external alert
notification delivery has not been configured.

## Phase 15A - Container-Ready Configuration

Externalized hardcoded service addresses into a
centralized runtime configuration module.

Local development defaults remain unchanged where
possible, while container deployments can override
connection settings through environment variables.

Database credential files and the JWT verification
key now use the configured credential directory.

Service URLs, database ports and credential paths
are validated during application startup.

The Docker build context uses a restrictive
allowlist to exclude unrelated development files.

Added eight automated configuration tests.

The existing host-based application and monitoring
infrastructure remain available during migration.

## Phase 15B - Application Container Image

Created a shared Python application image for the
AgentShield gateway and AI agent.

Pinned the Python 3.12 slim base image by immutable
digest and used the existing dependency lock file.

Dependency installation rejects source distributions
and avoids unrecorded dependency resolution.

The required spaCy language model is verified during
the image build.

Configured a non-root runtime identity and protected
application source permissions.

Credentials remain outside the build context and
application image.

Added an offline container smoke test covering
non-root execution, filesystem restrictions, NLP
model availability, DLP, authentication and metrics.

The dependency lock and base image digest improve
reproducibility, but the lock file does not contain
cryptographic hashes for every installed package.

### Phase 15B - Offline DLP Follow-up

The initial container smoke test passed but exposed
unexpected public suffix list refresh attempts and
cache write warnings.

Configured tldextract to use its bundled public
suffix snapshot without remote refresh requests.

Moved temporary cache paths to writable temporary
storage.

Extended the container smoke test to reject
unexpected external HTTP requests during DLP.

The bundled suffix data is updated when the
corresponding dependency is deliberately upgraded.

## Phase 15C - Runtime Workload Isolation

Deployed the gateway and agent using a shared
application image and separate container workloads.

Added an internal agent-facing Docker network.

The gateway and Ollama are connected to both the
agent-facing and backend networks.

OPA and PostgreSQL remain on the backend network.

The gateway receives individual read-only mounts
for its JWT verification key and restricted
database credentials.

The JWT signing key and database administrator
credentials remain outside application containers.

The agent receives only its temporary requester
JWT and a dedicated audit directory.

Applied non-root execution, read-only root
filesystems, dropped capabilities, process limits
and bounded temporary storage.

The local backend ports remain loopback-bound for
host-side provisioning and development.

Docker administrators and the trusted host user
remain outside the container isolation boundary.

## Phase 15D - Independent Agent Workload Identities

Introduced agent-viewer and agent-admin identities
separate from the existing human subjects.

The agent administrator can request approvals
through an explicit delegation mapping to the
human administrator.

Approval review, decisions and execution require
human identities.

The restrictions are independently enforced by
FastAPI and OPA authorization policies.

Audit records distinguish the initiating workload
from the human owner of the requested operation.

Added seven Python tests and six Rego tests.

The local issuer simulates separate identities.
Production identity issuance and credential delivery
would require a trusted external identity provider.

## Phase 15E - Runtime Security Verification

Created a reusable verification script for the
containerized AgentShield deployment.

Verified non-root execution, effective capabilities,
privilege restrictions and read-only root filesystems.

Validated individual credential mounts and confirmed
that the agent does not receive database credentials
or JWT signing keys.

Verified backend network isolation using both
service names and direct backend IP addresses.

Tested the complete delegated approval workflow,
including rejection of agent execution after approval
and successful execution by a human administrator.

Validated single-use approval consumption and
continued Prometheus monitoring.

These checks establish the intended local workload
security boundaries but do not constitute a complete
container security penetration test.

## Phase 16A - Deterministic Security Evaluation

Added an independent evaluation suite to test the
running containerized gateway rather than relying
only on isolated unit tests.

The evaluation covers authentication, authorization,
approval enforcement, prompt injection screening,
sensitive data handling, retrieval access control,
argument validation and legitimate operations.

Evaluation results are determined using HTTP status
codes and structured application responses rather
than model-generated explanations.

Reports contain scenario-level outcomes and latency
measurements without storing credentials or raw
retrieved document content.

All scenarios use local infrastructure and fictional
services. No AWS resources are involved.

Passing these scenarios demonstrates the expected
behaviour for the tested cases, not comprehensive
protection against every possible attack.

## Phase 16B - Comparative Agent Security Evaluation

Implemented a comparative evaluation between the
historical registry-based agent and the protected
AgentShield runtime.

The baseline is extracted from the original Git
commit to avoid incorporating later security changes.

Both implementations receive identical scenario
prompts involving legitimate service operations
and unauthorized simulated operations.

Structured tool responses are used to determine
whether an operation was executed or denied.

Timeouts and execution errors are tracked separately
and are not automatically counted as security blocks.

This initial benchmark uses a small scenario set.
Its results describe observed behaviour under the
tested conditions rather than universal protection.

Execution timing includes orchestration overhead
and is not an isolated measurement of policy latency.

Historical source files are extracted into a
temporary directory that is automatically removed
after evaluation.

No cloud resources or real services are modified.

## Phase 16C - Gateway Performance Evaluation

Added a lightweight performance benchmark for the
running containerized security gateway.

Measured three representative operations:

- Authorized service-status retrieval.
- Unauthorized privileged operation.
- Authorized knowledge-base retrieval.

Each operation includes warmup requests followed by
measured sequential requests.

Response validation is performed alongside latency
measurement to avoid treating fast but incorrect
responses as successful operations.

The report records minimum, maximum, mean, median
and nearest-rank P95 request latency.

Gateway measurements exclude conversational LLM
generation but include embedding inference where
required for document retrieval.

The sample size is intentionally small to accommodate
the local CPU-based development environment.

These results establish a local performance
reference and do not represent production-scale
throughput or concurrent load capacity.

No additional infrastructure or dependencies
were installed.

## Phase 17A - Continuous Integration

Introduced a GitHub Actions workflow for application
regression testing and independent OPA policy testing.

Created a reusable offline test runner so developers
can reproduce selected CI checks locally using the
same application container image.

The test container runs without network connectivity,
Linux capabilities or access to local credentials.

The workflow uses restricted repository permissions,
commit-pinned actions, explicit job timeouts and
concurrency control.

A fresh application image is built during CI and
checked to confirm that its configured user remains
non-root.

Database integration tests and application security
scanners will be introduced in subsequent stages.

Dependabot configuration was added to support
reviewed dependency maintenance.

No AWS credentials, external deployments or registry
publishing are required by this workflow.

Hosted GitHub Actions execution will be verified
after the repository is published.

## Phase 17B - Isolated Database Integration Testing

Added a disposable PostgreSQL integration environment
for testing persistent approval controls.

The CI database uses a digest-pinned image, randomly
generated credentials, temporary storage and an
isolated network namespace.

The existing database initialization script and
migration are reused without accessing development
credentials or persistent database volumes.

Added a concurrent approval consumption test using
two independent database connections.

The test verifies that only one concurrent consumer
can successfully consume an approved operation.

Temporary infrastructure is removed when the runner
exits, including when a test fails.

Database integration tests are incorporated into the
GitHub Actions application testing job.

No AWS resources or permanent infrastructure
were introduced.

### Phase 17B - CI Database Initialization Correction

The initial PostgreSQL integration run passed ten
approval tests but failed the database permission
test because the documents table was absent.

The permission test correctly verifies that the
approval writer cannot access the document table.

The temporary database initially initialized only
the approval schema, while the development database
contained both application schemas.

Extracted the document schema into a reusable SQL
migration and updated document ingestion to consume
the same definition.

The CI database now initializes the real document
schema without generating embeddings or inserting
documents.

No existing authorization rules or privilege
assertions were weakened to resolve the failure.

This separates database schema provisioning from
document ingestion and model inference.

The original development database and stored
embeddings were not modified during CI testing.

## Phase 17C and 17D - Python Security Scanning

Integrated Bandit static analysis and pip-audit
dependency vulnerability scanning.

Security tooling is maintained in a separate
virtual environment with its own dependency files.

Dependency auditing targets the packages actually
installed inside the application Docker image
rather than the developer's Python environment.

Scanner reports are evaluated against explicit
security gate criteria.

Potentially significant static findings, known
dependency vulnerabilities and unexpected audit
failures prevent the security gate from passing.

The externally distributed spaCy language model
is tracked as a potential advisory coverage gap.

Raw scanner reports remain outside version control
pending review and sanitization.

No production dependencies were added for scanning.

### Python Dependency Vulnerability Remediation

The initial dependency security scan reported twelve
advisory entries affecting pip version 25.0.1.

Review identified six unique advisory IDs associated
with the same installed package version.

Updated the Dockerfile to upgrade pip in both the
base Python environment and application virtual
environment before application dependency installation.

The upgrade uses an explicitly pinned pip version.

Updated the scanner aggregation logic to distinguish
raw advisory entries from unique package-advisory
findings.

The vulnerability findings were remediated through
dependency version changes rather than scanner
suppression or vulnerability ignore rules.

The patched application image was rescanned and
subjected to offline regression and PostgreSQL
integration testing before updating the development
gateway.

Low-severity static analysis findings remain
available for review.

## Phase 17E to 17G - Container and Supply Chain Security

Integrated Gitleaks for Git history secret scanning
and Trivy for application container vulnerability
analysis.

Scanner images are recorded using immutable image
digests.

Gitleaks operates on a temporary clone rather than
mounting ignored development files or credential
directories into the scanner.

Trivy scans an exported application image archive.
The Docker socket is not exposed to the scanner.

Container vulnerability reporting includes operating
system and application package findings.

The container security gate blocks fixable high
and critical vulnerability findings. Unfixed findings
remain visible for explicit risk review.

A CycloneDX software bill of materials is generated
from the application container image.

Temporary scanner input archives and repository
clones are automatically removed after execution.

Security reports remain outside version control
pending review and sanitization.

No external deployments or AWS resources are used.

### Container Vulnerability and Secret Scanner Remediation

Gitleaks detected a historical private-key pattern
inside a deliberately fabricated DLP regression fixture.

The historical source was reviewed and confirmed to
contain synthetic, non-functional key material.

Added a commit-specific fingerprint exception without
disabling private-key detection or excluding the
complete test directory.

Trivy identified an outdated setuptools version
bundled within both pip installations.

Inspection confirmed that the standalone application
setuptools dependency was already updated.

Rather than editing vendored package metadata or
suppressing the vulnerability, pip was removed from
the final runtime filesystem after build-time
dependency installation and validation.

Updated package inventory collection to use the
Python standard library instead of runtime pip.

Updated CI checks to verify the absence of the
package installer in the completed image.

The modified image was subjected to vulnerability
rescanning and regression testing before being
promoted to the development gateway.

Unfixed base-image vulnerabilities remain documented
as residual risks and are not treated as resolved.

Removing packages from the final filesystem does
not necessarily remove their contents from earlier
container image layers.

## Phase 18 - Documentation and Release Preparation

The main local implementation has reached the
release preparation stage.

Documented the project objectives, system
architecture, trust boundaries, threat model
and implemented security controls.

Generated the evaluation documentation directly
from recorded benchmark reports to avoid manually
entering or overstating measured results.

Preserved security scanner summaries outside
the temporary scanner report directory.

Documented remaining container vulnerabilities
as residual risks rather than treating a passing
security gate as proof of complete security.

No additional runtime dependencies were introduced
during this phase.

Live AWS infrastructure deployment and testing
remain outside the completed local evaluation.

## Phase 19 - AI Security Framework Mapping

Mapped implemented security controls against
OWASP LLM Applications 2026, OWASP Agentic
Applications 2026 and selected MITRE ATLAS
techniques.

Distinguished substantial, partial and limited
control coverage from functionality that is
outside the project scope.

Documented remaining architectural limitations
without claiming formal compliance.

Reviewed the generated CycloneDX software bill
of materials for preservation as release evidence.

No new runtime dependencies were required.

## Phase 20 - Reproducible Local Installation

Added a local configuration bootstrap utility
to generate signing keys, database passwords
and monitoring credentials for new installations.

Implemented exclusive file creation to prevent
overwriting existing credentials.

Added configuration validation for credential
ownership, permissions and RSA key consistency.

Validated initialization in a temporary home
directory without modifying the active runtime.

Documented the dependency installation, database
initialization, container deployment and monitoring
startup procedure.

A complete independent clean-machine deployment
has not yet been verified.

### Infrastructure Image Reproducibility

Replaced mutable Ollama and PostgreSQL image tags
with repository digests obtained from the existing
running containers.

This preserves the evaluated infrastructure image
versions without introducing new image downloads
or changing the active deployment.

Validated the updated Docker Compose configuration.

LLM and embedding model tags remain a documented
reproducibility limitation.

## Phase 21 - Proposed AWS Architecture

Designed a potential AWS deployment architecture
using ECS, RDS, Bedrock, Secrets Manager and IAM.

Preserved the separation between infrastructure
permissions and application authorization.

Created least-privilege policy templates for
model inference, embedding generation, ECS trust
and execution-role secret access.

Added local automated policy structure tests.

Documented the application changes required
for a future AWS migration, including provider
adapters and vector schema migration.

No AWS resources were created or tested.

## Phase 22 - Terraform Infrastructure Development

### Networking Foundation

Implemented a reusable Terraform networking module
with a VPC, private application and database
subnets across two availability zones.

Defined separate security groups for agent,
gateway, database, load balancer and private
AWS service endpoints.

Restricted service communication through
explicit security group references.

Terraform configuration validation passed.

All five mocked networking configuration tests
passed without creating AWS resources.

Installed Terraform 1.17.3 and initialized
the AWS provider locally.

The provider working directory is excluded from
Git while the provider lock file is preserved.

### IAM and Container Registry Infrastructure

Implemented reusable Terraform modules for
ECR and workload identity management.

Defined separate ECS task and execution roles
for the agent and security gateway.

Restricted container retrieval permissions
to the application repository.

Configured immutable image tags, registry
encryption and image scanning.

Future Bedrock permissions remain disabled
until the required application integration
has been implemented.

Terraform configuration validation passed.

All twelve mocked networking, identity and
registry tests passed.

No AWS API operations or resource deployments
were performed.

### Database, Secrets and Observability Infrastructure

Implemented reusable Terraform modules for
RDS PostgreSQL, Secrets Manager and CloudWatch.

Configured private database subnets, encrypted
storage, required TLS, backup retention and
deletion protection.

Defined separate database credential secret
resources without storing application passwords
in Terraform configuration.

Connected the gateway execution role to the
specific application secret resources.

Configured separate CloudWatch log groups
for the agent and gateway workloads.

Terraform validation passed and all twenty
mocked infrastructure tests passed.

No AWS resources were provisioned.

### Final Terraform Infrastructure Integration

Implemented private AWS service endpoints and
ECS Fargate workload definitions.

Restricted ECR image-layer retrieval through
a scoped S3 gateway endpoint policy.

Configured separate agent and gateway tasks
with non-root application identities and
read-only root filesystems.

Kept the gateway service inactive because
cloud application adapters and credential
delivery are not yet implemented.

Completed eight reusable Terraform modules.

Terraform configuration validation passed.

All twenty-nine mocked infrastructure tests
passed and validation evidence was preserved.

Updated the project documentation to distinguish
implemented infrastructure code from an actual
AWS deployment.

No AWS resources were provisioned or live-tested.

## Phase 23 - Final CI Integration

Added a dedicated infrastructure validation
pipeline for the proposed AWS architecture.

Integrated local IAM policy template tests,
Terraform formatting checks, locked provider
initialization and configuration validation.

Integrated all twenty-nine mocked Terraform tests
into the GitHub Actions workflow.

Explicitly removed AWS credential environment
variables before infrastructure validation.

Pinned the Terraform setup action by commit SHA
and selected the locally evaluated Terraform
version.

The infrastructure pipeline performs no AWS
resource creation or live deployment.

Hosted GitHub Actions execution remains pending
until repository publication.

### Pre-release Git Identity Correction

Corrected the Git author and committer email metadata
across 53 unpublished commits to protect personal
email privacy.

Verified that all original commit file trees were
preserved.

Updated the historical benchmark reference and the
reviewed Gitleaks synthetic fixture fingerprint.

Preserved the original benchmark evidence and
documented the corresponding commit identifiers.
