#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "${ROOT}"

source security/scanner-images.env

IMAGE="${1:-agentshield-app:ci}"

REPORT_DIR="${ROOT}/security/reports"

CACHE_DIR="${ROOT}/security/cache/trivy"

mkdir -p "${REPORT_DIR}" "${CACHE_DIR}"

WORK_DIR="$(mktemp -d)"

trap 'rm -rf -- "${WORK_DIR}"' EXIT

rm -f \
  "${REPORT_DIR}/trivy-image.json" \
  "${REPORT_DIR}/agentshield.sbom.cdx.json" \
  "${REPORT_DIR}/image-security-summary.json"

echo "Exporting application image."

docker image save \
  -o "${WORK_DIR}/agentshield.tar" \
  "${IMAGE}"


scan_image() {

    docker run --rm \
      --memory 2g \
      --cpus 2 \
      --cap-drop ALL \
      --security-opt no-new-privileges \
      --user "$(id -u):$(id -g)" \
      -e HOME=/tmp \
      --mount "type=bind,source=${WORK_DIR}/agentshield.tar,target=/scan/image.tar,readonly" \
      --mount "type=bind,source=${CACHE_DIR},target=/cache" \
      "${TRIVY_IMAGE}" \
      --cache-dir /cache \
      image \
      --input /scan/image.tar \
      --timeout 15m \
      "$@"

}


echo "Scanning operating system and application packages."

scan_image \
  --scanners vuln \
  --format json \
  --exit-code 0 \
  > "${REPORT_DIR}/trivy-image.json"


echo "Generating CycloneDX software bill of materials."

scan_image \
  --format cyclonedx \
  > "${REPORT_DIR}/agentshield.sbom.cdx.json"


python3 - <<'PY'

import json

from collections import Counter
from pathlib import Path


directory = Path("security/reports")

report = json.loads(
    (directory / "trivy-image.json").read_text()
)

sbom = json.loads(
    (directory / "agentshield.sbom.cdx.json").read_text()
)

results = report.get("Results")

if not isinstance(results, list) or not results:

    raise RuntimeError(
        "No container vulnerability scan results found."
    )

if sbom.get("bomFormat") != "CycloneDX":

    raise RuntimeError("Invalid SBOM format.")


findings = []

for result in results:

    for vulnerability in result.get("Vulnerabilities") or []:

        findings.append({
            "target": result.get("Target"),
            "type": result.get("Type"),
            "id": vulnerability.get("VulnerabilityID"),
            "package": vulnerability.get("PkgName"),
            "installed": vulnerability.get("InstalledVersion"),
            "fixed": vulnerability.get("FixedVersion"),
            "severity": vulnerability.get("Severity", "UNKNOWN"),
        })


severity_counts = Counter(
    finding["severity"]
    for finding in findings
)


blocking = [
    finding
    for finding in findings
    if finding["severity"] in {"HIGH", "CRITICAL"}
    and finding.get("fixed")
]


unfixed_high_critical = [
    finding
    for finding in findings
    if finding["severity"] in {"HIGH", "CRITICAL"}
    and not finding.get("fixed")
]


summary = {
    "total_finding_entries": len(findings),
    "severity_counts": dict(severity_counts),
    "fixable_high_critical": len(blocking),
    "unfixed_high_critical": len(unfixed_high_critical),
    "blocking_findings": blocking,
    "unfixed_findings": unfixed_high_critical,
    "sbom_format": sbom["bomFormat"],
    "sbom_components": len(sbom.get("components", [])),
    "security_gate_passed": not blocking,
}

(directory / "image-security-summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

print(json.dumps(summary, indent=2))

if blocking:

    print("\nContainer security gate: FAILED")

    raise SystemExit(1)

print("\nContainer security gate: PASSED")

PY

