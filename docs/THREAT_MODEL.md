# AgentShield Threat Model

## Protected Assets

- AI agent tool execution permissions.
- Restricted knowledge base documents.
- JWT signing material and database credentials.
- Human approval requests and decisions.
- Security audit records.
- Gateway and model availability.

## Threat Actors

- An unauthenticated API client.
- An authenticated user with insufficient privileges.
- A malicious or compromised AI workload.
- A document containing untrusted instructions.
- A client attempting resource exhaustion.

The local host administrator and Docker administrator
are trusted within this prototype.

## Threats and Mitigations

| Threat | Implemented control | Residual risk |
|---|---|---|
| Direct prompt injection | Input screening and independent authorization | Novel instructions may evade screening |
| Indirect prompt injection | Retrieved document quarantine | Semantic attacks may evade pattern detection |
| Excessive agency | Registered tools and execution budgets | Allowed tools may still have unintended effects |
| Unauthorized tool execution | JWT, RBAC and OPA | Trusted policy or identity configuration compromise |
| Privilege escalation | Server-side identity mapping | Local signing authority compromise |
| Sensitive information exposure | DLP and restricted retrieval | Unknown sensitive data patterns |
| Unauthorized document retrieval | Role-aware SQL filtering | Application or database credential compromise |
| Approval bypass | Independent approval and exact operation binding | Compromised trusted approver |
| Approval replay | Expiry and atomic single-use consumption | External execution failure after consumption |
| Repeated tool execution | Operation fingerprinting | Separate agent runs may repeat permitted operations |
| Resource exhaustion | Request limits, rate limits and execution budgets | Distributed or pre-authentication abuse |
| Agent lateral movement | Container network isolation | Host or Docker compromise |
| Dependency compromise | Dependency scanning and container scanning | Unknown and unfixed vulnerabilities |
| Credential exposure | Restricted mounts and secret scanning | Host-level credential theft |
| Audit manipulation | Structured local logging | Local administrators can modify stored logs |

## Security Principles

1. Never use an LLM as the final authorization authority.
2. Treat model-generated tool requests as untrusted.
3. Validate tool arguments before execution.
4. Deny protected operations during policy failures.
5. Separate requesting and approving identities.
6. Restrict workload credentials and network access.
7. Preserve security evidence without storing raw secrets.

## Accepted Prototype Limitations

The authorization system uses a local JWT issuer
rather than an enterprise identity provider.

The rate limiter operates within the gateway
process and is not distributed.

Prompt injection screening and DLP are imperfect
detection mechanisms.

Audit files are not immutable.

Service operations are simulated.

A real production rollout requires a separate
security assessment, infrastructure hardening
and approval of remaining security risks.
