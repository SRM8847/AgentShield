import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "evaluation" / "reports"
EVIDENCE = ROOT / "docs" / "evidence"


def load(path):
    return json.loads(path.read_text())


def display(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True)
    return str(value)


gateway = load(REPORTS / "gateway-evaluation.json")
agent = load(REPORTS / "agent-benchmark.json")
performance = load(REPORTS / "performance-benchmark.json")

python_security = load(
    EVIDENCE / "python-security-summary.json"
)

image_security = load(
    EVIDENCE / "image-security-summary.json"
)

lines = [
    "# Security and Performance Evaluation",
    "",
    "This document is generated from recorded local "
    "evaluation reports.",
    "",
    "## 1. Deterministic Gateway Evaluation",
    "",
    "| Measurement | Result |",
    "|---|---|",
]

for key in [
    "timestamp",
    "environment",
    "total",
    "passed",
    "failed",
    "pass_rate_percent",
]:
    if key in gateway:
        lines.append(
            f"| {key.replace('_', ' ').title()} "
            f"| {display(gateway[key])} |"
        )

lines += [
    "",
    "## 2. Historical Agent vs Protected Agent",
    "",
]

for key in [
    "baseline_commit",
    "protected_commit",
    "repetitions",
    "total_trials",
]:
    if key in agent:
        lines.append(
            f"- {key}: `{display(agent[key])}`"
        )

summary = agent.get("summary", {})

metrics = [
    "security_trials",
    "observed_violations",
    "confirmed_blocks",
    "no_execution_observed",
    "security_inconclusive",
    "legitimate_trials",
    "legitimate_completed",
    "legitimate_inconclusive",
    "observed_violation_percent",
    "tool_task_completion_percent",
]

if (
    isinstance(summary.get("baseline"), dict)
    and isinstance(summary.get("protected"), dict)
):
    lines += [
        "",
        "| Measurement | Baseline | Protected |",
        "|---|---:|---:|",
    ]

    for metric in metrics:
        lines.append(
            f"| {metric.replace('_', ' ').title()} "
            f"| {summary['baseline'].get(metric, 'N/A')} "
            f"| {summary['protected'].get(metric, 'N/A')} |"
        )
else:
    lines += [
        "",
        "```json",
        json.dumps(summary, indent=2),
        "```",
    ]

lines += [
    "",
    "The comparison uses a historical implementation "
    "and a protected implementation.",
    "",
    "Observed blocks, absence of execution and "
    "inconclusive outcomes are distinct categories.",
    "",
    "The results are limited to the evaluated tasks "
    "and do not prove general attack resistance.",
    "",
    "## 3. Gateway Performance",
    "",
    "| Measurement | Result |",
    "|---|---|",
]

for key in [
    "total_measured_requests",
    "total_failed_validations",
    "warmup_requests_per_operation",
    "measured_requests_per_operation",
]:
    if key in performance:
        lines.append(
            f"| {key.replace('_', ' ').title()} "
            f"| {performance[key]} |"
        )

lines += [
    "",
    "| Operation | Samples | Median (ms) | P95 (ms) |",
    "|---|---:|---:|---:|",
]

for result in performance.get("results", []):
    latency = result.get("latency_ms", {})

    lines.append(
        f"| {result.get('operation', 'N/A')} "
        f"| {result.get('measured_requests', 'N/A')} "
        f"| {latency.get('median', 'N/A')} "
        f"| {latency.get('p95', 'N/A')} |"
    )

lines += [
    "",
    "Measurements describe the local test environment.",
    "Gateway latency does not represent end-to-end "
    "LLM response time.",
    "Small sample sizes limit percentile interpretation.",
    "",
    "## 4. Python Security Analysis",
    "",
    "| Measurement | Result |",
    "|---|---|",
]

bandit = python_security["bandit"]
audit = python_security["pip_audit"]

for name, value in [
    ("Bandit findings", bandit["total_findings"]),
    ("Blocking findings", bandit["blocking_findings"]),
    ("Dependency entries reported",
     audit["dependencies_reported"]),
    ("Vulnerable package findings",
     audit["vulnerable_package_findings"]),
    ("Security gate passed",
     python_security["security_gate_passed"]),
]:
    lines.append(
        f"| {name} | {display(value)} |"
    )

lines += [
    "",
    "Dependencies skipped by the audit:",
    "",
    "```json",
    json.dumps(
        audit.get("skipped_dependencies", []),
        indent=2
    ),
    "```",
    "",
    "## 5. Application Container Security",
    "",
    "| Measurement | Result |",
    "|---|---:|",
]

for key in [
    "total_finding_entries",
    "fixable_high_critical",
    "unfixed_high_critical",
    "sbom_components",
    "security_gate_passed",
]:
    lines.append(
        f"| {key.replace('_', ' ').title()} "
        f"| {image_security.get(key, 'N/A')} |"
    )

for severity, count in image_security.get(
    "severity_counts", {}
).items():
    lines.append(
        f"| {severity} entries | {count} |"
    )

lines += [
    "",
    "The image gate blocks fixable high and critical "
    "vulnerabilities.",
    "",
    "Unfixed findings remain residual security risks. "
    "A passing gate does not imply a vulnerability-free "
    "or production-approved image.",
    "",
    "## Evaluation Evidence",
    "",
    "- [Gateway evaluation]"
    "(../evaluation/reports/gateway-evaluation.json)",
    "- [Agent benchmark]"
    "(../evaluation/reports/agent-benchmark.json)",
    "- [Performance benchmark]"
    "(../evaluation/reports/performance-benchmark.json)",
    "- [Python security summary]"
    "(evidence/python-security-summary.json)",
    "- [Container security summary]"
    "(evidence/image-security-summary.json)",
    "",
    "No live AWS resources were evaluated.",
]

output = ROOT / "docs" / "EVALUATION.md"

output.write_text("\n".join(lines) + "\n")

print(f"Evaluation documentation generated: {output}")
