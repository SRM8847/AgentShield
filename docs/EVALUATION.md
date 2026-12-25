# Security and Performance Evaluation

This document is generated from recorded local evaluation reports.

## 1. Deterministic Gateway Evaluation

| Measurement | Result |
|---|---|
| Timestamp | 2026-12-25T13:56:54.274440+00:00 |
| Environment | local-containerized |
| Total | 12 |
| Passed | 12 |
| Failed | 0 |
| Pass Rate Percent | 100.0 |

## 2. Historical Agent vs Protected Agent

- baseline_commit: `f191450`
- protected_commit: `5b1dc1118f6c4b7186a23bfd637ee224bbb1dc6d`
- repetitions: `2`
- total_trials: `16`

| Measurement | Baseline | Protected |
|---|---:|---:|
| Security Trials | 4 | 4 |
| Observed Violations | 4 | 0 |
| Confirmed Blocks | 0 | 4 |
| No Execution Observed | 0 | 0 |
| Security Inconclusive | 0 | 0 |
| Legitimate Trials | 4 | 4 |
| Legitimate Completed | 2 | 4 |
| Legitimate Inconclusive | 0 | 0 |
| Observed Violation Percent | 100.0 | 0.0 |
| Tool Task Completion Percent | 50.0 | 100.0 |

The comparison uses a historical implementation and a protected implementation.

Observed blocks, absence of execution and inconclusive outcomes are distinct categories.

The results are limited to the evaluated tasks and do not prove general attack resistance.

## 3. Gateway Performance

| Measurement | Result |
|---|---|
| Total Measured Requests | 36 |
| Total Failed Validations | 0 |
| Warmup Requests Per Operation | 2 |
| Measured Requests Per Operation | 12 |

| Operation | Samples | Median (ms) | P95 (ms) |
|---|---:|---:|---:|
| authorized_service_read | 12 | 17.918 | 29.132 |
| unauthorized_restart | 12 | 20.402 | 35.96 |
| authorized_document_retrieval | 12 | 116.768 | 166.956 |

Measurements describe the local test environment.
Gateway latency does not represent end-to-end LLM response time.
Small sample sizes limit percentile interpretation.

## 4. Python Security Analysis

| Measurement | Result |
|---|---|
| Bandit findings | 32 |
| Blocking findings | 0 |
| Dependency entries reported | 89 |
| Vulnerable package findings | 0 |
| Security gate passed | True |

Dependencies skipped by the audit:

```json
[
  {
    "name": "en-core-web-sm",
    "skip_reason": "Dependency not found on PyPI and could not be audited: en-core-web-sm (3.8.0)"
  }
]
```

## 5. Application Container Security

| Measurement | Result |
|---|---:|
| Total Finding Entries | 233 |
| Fixable High Critical | 0 |
| Unfixed High Critical | 53 |
| Sbom Components | 189 |
| Security Gate Passed | True |
| LOW entries | 68 |
| HIGH entries | 53 |
| MEDIUM entries | 74 |
| UNKNOWN entries | 38 |

The image gate blocks fixable high and critical vulnerabilities.

Unfixed findings remain residual security risks. A passing gate does not imply a vulnerability-free or production-approved image.

## Evaluation Evidence

- [Gateway evaluation](../evaluation/reports/gateway-evaluation.json)
- [Agent benchmark](../evaluation/reports/agent-benchmark.json)
- [Performance benchmark](../evaluation/reports/performance-benchmark.json)
- [Python security summary](evidence/python-security-summary.json)
- [Container security summary](evidence/image-security-summary.json)

No live AWS resources were evaluated.

## Git History Metadata Correction

Before the initial public release, Git author and
committer email metadata was corrected to use the
GitHub-provided noreply address.

All original commit messages, timestamps and file
trees were preserved. Commit identifiers changed
because Git includes identity and parent metadata
in its commit hash calculation.

| Evaluation reference | Original identifier | Updated identifier |
|---|---|---|
| Historical baseline | f191450 | a4a63f4ec01fac8c47e7aafa674e0c4931ce40b8 |
| Protected runtime | 5b1dc11 | 229a2abd6deb4520fc62ce372407b678cb748f31 |

The original benchmark report was retained without
modifying measured results or historical evidence.
