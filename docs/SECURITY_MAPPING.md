# AI Security Framework Mapping

## Purpose

This document maps AgentShield's implemented
security controls to recognized AI security
risk categories and adversarial techniques.

The mappings describe relevant security controls
and their limitations. They do not represent
formal compliance or certification.

## OWASP LLM Applications 2026

| Risk ID | Risk area | AgentShield controls | Coverage |
|---|---|---|---|
| LLM01 | Prompt manipulation | Input screening, document quarantine, independent tool authorization | Partial |
| LLM02 | Confidential information exposure | Presidio DLP, credential redaction, document authorization | Partial |
| LLM03 | Excessive agent autonomy | Tool registry, OPA authorization, human approval, runtime budgets | Substantial |
| LLM04 | Supply chain risks | Locked dependencies, Bandit, pip-audit, Trivy, Gitleaks, SBOM | Partial |
| LLM05 | Data or model poisoning | Retrieved document screening | Limited |
| LLM06 | Resource consumption | Prompt limits, rate limiting, execution budgets, concurrency controls | Partial |
| LLM07 | Incorrect model information | Tool-backed service status, response validation | Limited |
| LLM08 | Hidden context disclosure | Instruction disclosure screening and DLP | Partial |
| LLM09 | Vector retrieval security | Identity-aware document filtering, restricted database role | Partial |
| LLM10 | Unsafe model output processing | Strict schemas, tool argument validation, deterministic execution boundary | Substantial |

The coverage classifications are qualitative
engineering assessments, not official OWASP scores.

## OWASP Agentic Applications 2026

| Risk ID | Risk area | AgentShield controls | Coverage |
|---|---|---|---|
| ASI01 | Agent goal manipulation | Prompt screening, policy enforcement outside the model | Partial |
| ASI02 | Tool abuse | Registered tools, argument validation, execution budgets, approval controls | Substantial |
| ASI03 | Identity and permission abuse | JWT verification, trusted role mapping, workload identity separation | Substantial |
| ASI04 | Agent supply chain compromise | Dependency locking, vulnerability scanning, SBOM generation | Partial |
| ASI05 | Unintended code execution | Fixed tool registry, no unrestricted command tool, restricted containers | Partial |
| ASI06 | Context and memory manipulation | Retrieved document screening and quarantine | Partial |
| ASI07 | Unsafe agent-to-agent communication | No multi-agent communication feature | Outside scope |
| ASI08 | Failure propagation | Fail-closed authorization, timeouts, execution limits, no automatic workflow retries | Partial |
| ASI09 | Exploitation of human trust | Independent review of exact operations before execution | Partial |
| ASI10 | Compromised agent behavior | Runtime constraints, restricted identities, network isolation and audit events | Partial |

## MITRE ATLAS Technique Mapping

| Technique ID | Technique | Relevant defensive control | Evidence |
|---|---|---|---|
| AML.T0051 | LLM prompt injection | Prompt screening, independent policy authorization | Guardrail tests and gateway evaluation |
| AML.T0080 | Agent context poisoning | Retrieved document quarantine and access restrictions | Document screening and retrieval tests |
| AML.T0029 | AI service denial | Rate limits, request limits, concurrency and execution budgets | Runtime and request guard tests |
| AML.T0101 | Destructive operations through agent tools | Restricted tool registry and independent approval workflow | Simulated privileged operation tests |

The destructive-operation mapping concerns
preventive controls only. No destructive tool
or real infrastructure was evaluated.

The listed techniques represent selected relevant
threats rather than complete MITRE ATLAS coverage.

## Verification Evidence

Implemented controls can be reviewed through:

- tests/test_guardrails.py
- tests/test_dlp_integration.py
- tests/test_gateway.py
- tests/test_retrieval.py
- tests/test_approval_api.py
- tests/test_approvals.py
- tests/test_workload_identity.py
- tests/test_runtime.py
- tests/test_rate_limit.py
- tests/test_request_guard.py
- policies/tests/
- evaluation/reports/
- docs/EVALUATION.md

## Remaining Security Gaps

The prototype does not currently implement:

- Model training integrity verification.
- Comprehensive behavioral anomaly detection.
- Distributed denial-of-service protection.
- Enterprise identity federation.
- Immutable external audit retention.
- Multi-agent communication security.
- Comprehensive semantic prompt injection detection.
- Formal model artifact attestation.

These limitations should be considered before
adapting the architecture for production workloads.

## References

- OWASP Top 10 for LLM Applications 2026:
  https://genai.owasp.org/top-10-for-llm-applications-2026/

- OWASP Top 10 for Agentic Applications 2026:
  https://genai.owasp.org/top-10-for-agentic-applications-2026/

- MITRE ATLAS:
  https://atlas.mitre.org/

Framework references reviewed on December 25, 2026.
