#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "${ROOT}"

IMAGE="${1:-agentshield-app:ci}"

SECURITY_PYTHON="${SECURITY_PYTHON:-${ROOT}/.venv-security/bin/python}"

REPORT_DIR="${ROOT}/security/reports"

mkdir -p "${REPORT_DIR}"

rm -f \
  "${REPORT_DIR}/bandit.json" \
  "${REPORT_DIR}/pip-audit.json"


echo "Running Bandit static security analysis."

BANDIT_EXIT=0

"${SECURITY_PYTHON}" -m bandit \
  -r app scripts evaluation \
  -f json \
  -o "${REPORT_DIR}/bandit.json" \
  || BANDIT_EXIT=$?


echo "Extracting installed application dependencies."

docker run --rm \
  --network none \
  --entrypoint python \
  "${IMAGE}" \
  -c 'import json; from importlib.metadata import distributions; print(json.dumps([{"name": d.metadata["Name"], "version": d.version} for d in distributions()]))' \
  > "${REPORT_DIR}/image-packages.json"


"${SECURITY_PYTHON}" - <<'PY'

import json

from pathlib import Path

directory = Path("security/reports")

packages = json.loads(
    (directory / "image-packages.json").read_text()
)

assert packages, "Application package inventory is empty."

requirements = sorted(
    f"{package['name']}=={package['version']}"
    for package in packages
)

(directory / "image-packages.txt").write_text(
    "\n".join(requirements) + "\n"
)

print(f"Installed packages: {len(packages)}")

PY


echo "Running dependency vulnerability analysis."

AUDIT_EXIT=0

"${SECURITY_PYTHON}" -m pip_audit \
  --requirement "${REPORT_DIR}/image-packages.txt" \
  --no-deps \
  --disable-pip \
  --format json \
  --output "${REPORT_DIR}/pip-audit.json" \
  || AUDIT_EXIT=$?


export BANDIT_EXIT
export AUDIT_EXIT


"${SECURITY_PYTHON}" - <<'PY'

import json
import os

from collections import Counter
from pathlib import Path

directory = Path("security/reports")

bandit = json.loads(
    (directory / "bandit.json").read_text()
)

audit = json.loads(
    (directory / "pip-audit.json").read_text()
)

bandit_results = bandit["results"]

severity_counts = Counter(
    finding["issue_severity"]
    for finding in bandit_results
)

blocking_findings = [
    finding
    for finding in bandit_results
    if finding["issue_severity"] in {"MEDIUM", "HIGH"}
    and finding["issue_confidence"] in {"MEDIUM", "HIGH"}
]

dependencies = audit["dependencies"]

vulnerabilities = []

skipped = []

for dependency in dependencies:

    if "skip_reason" in dependency:

        skipped.append(dependency)

        continue

    for vulnerability in dependency.get("vulns", []):

        vulnerabilities.append({
            "package": dependency.get("name"),
            "version": dependency.get("version"),
            "id": vulnerability["id"],
            "fix_versions": vulnerability.get(
                "fix_versions",
                [],
            ),
        })


def normalize_name(name):

    return name.lower().replace("_", "-").replace(".", "-")


raw_vulnerability_count = len(vulnerabilities)

unique_vulnerabilities = {}

for finding in vulnerabilities:

    key = (
        normalize_name(finding["package"]),
        finding["version"],
        finding["id"],
    )

    if key not in unique_vulnerabilities:

        unique_vulnerabilities[key] = finding.copy()

    else:

        previous = unique_vulnerabilities[key]

        previous["fix_versions"] = sorted(
            set(previous["fix_versions"])
            | set(finding["fix_versions"])
        )

vulnerabilities = list(
    unique_vulnerabilities.values()
)

expected_unavailable_packages = {
    "en-core-web-sm",
}

unexpected_skipped = [
    dependency
    for dependency in skipped
    if normalize_name(
        dependency.get("name", "")
    ) not in expected_unavailable_packages
]


scanner_errors = (
    bool(bandit.get("errors"))
    or int(os.environ["BANDIT_EXIT"]) not in {0, 1}
    or int(os.environ["AUDIT_EXIT"]) not in {0, 1}
    or (
        int(os.environ["AUDIT_EXIT"]) == 1
        and not vulnerabilities
    )
    or (
        int(os.environ["BANDIT_EXIT"]) == 1
        and not bandit_results
    )
)


passed = not (
    blocking_findings
    or vulnerabilities
    or unexpected_skipped
    or scanner_errors
)


summary = {
    "bandit": {
        "total_findings": len(bandit_results),
        "severity_counts": dict(severity_counts),
        "blocking_findings": len(blocking_findings),
        "blocking_details": [
            {
                "file": finding["filename"],
                "line": finding["line_number"],
                "rule": finding["test_id"],
                "severity": finding["issue_severity"],
                "confidence": finding["issue_confidence"],
            }
            for finding in blocking_findings
        ],
    },
    "pip_audit": {
        "dependencies_reported": len(dependencies),
        "raw_vulnerability_entries": raw_vulnerability_count,
        "vulnerable_package_findings": len(vulnerabilities),
        "vulnerabilities": vulnerabilities,
        "skipped_dependencies": skipped,
        "unexpected_skipped": unexpected_skipped,
    },
    "scanner_errors": scanner_errors,
    "security_gate_passed": passed,
}

(directory / "python-security-summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

print(json.dumps(summary, indent=2))

if not passed:

    print("\nPython security gate: FAILED")

    raise SystemExit(1)

print("\nPython security gate: PASSED")

PY

