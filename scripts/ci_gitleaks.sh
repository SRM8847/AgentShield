#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

source "${ROOT}/security/scanner-images.env"

REPORT_DIR="${ROOT}/security/reports/gitleaks"

mkdir -p "${REPORT_DIR}"

rm -f "${REPORT_DIR}/gitleaks.json"

WORK_DIR="$(mktemp -d)"

trap 'rm -rf -- "${WORK_DIR}"' EXIT

echo "Preparing temporary repository clone."

git clone \
  --quiet \
  --no-local \
  "${ROOT}" \
  "${WORK_DIR}/repository"

if [[ -f "${ROOT}/.gitleaksignore" ]]; then

    cp "${ROOT}/.gitleaksignore" \
       "${WORK_DIR}/repository/.gitleaksignore"

fi

SCAN_EXIT=0

docker run --rm \
  --network none \
  -w /repository \
  --read-only \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  --tmpfs /tmp:rw,nosuid,nodev,size=64m \
  --user "$(id -u):$(id -g)" \
  -e HOME=/tmp \
  --mount "type=bind,source=${WORK_DIR}/repository,target=/repository,readonly" \
  --mount "type=bind,source=${REPORT_DIR},target=/reports" \
  "${GITLEAKS_IMAGE}" \
  git \
  --log-opts="--all" \
  --redact=100 \
  --report-format json \
  --report-path /reports/gitleaks.json \
  --exit-code 10 \
  /repository \
  || SCAN_EXIT=$?

if [[ "${SCAN_EXIT}" == "0" ]]; then

    echo "Gitleaks security gate: PASSED"

elif [[ "${SCAN_EXIT}" == "10" ]]; then

    echo "Gitleaks security gate: FAILED"
    echo "Potential secrets detected. Review redacted metadata."

    exit 1

else

    echo "Gitleaks scanner execution failed."

    exit 1

fi
