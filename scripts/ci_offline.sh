#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

IMAGE="${1:-agentshield-app:ci}"

echo "Running offline AgentShield regression tests"
echo "Application image: ${IMAGE}"

docker run --rm \
  --network none \
  -e AGENTSHIELD_AUDIT_DIR=/tmp/agentshield-audit \
  --read-only \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  --tmpfs /tmp:rw,nosuid,nodev,size=128m \
  --memory 1g \
  --pids-limit 128 \
  --mount "type=bind,source=${ROOT}/tests,target=/ci-tests,readonly" \
  --entrypoint python \
  "${IMAGE}" \
  -c '
import unittest

patterns = [
    "test_registry.py",
    "test_response.py",
    "test_policy.py",
    "test_approval_policy.py",
    "test_operation_fingerprint.py",
    "test_runtime.py",
    "test_rate_limit.py",
    "test_request_guard.py",
    "test_guardrails.py",
    "test_dlp.py",
]

suite = unittest.TestSuite()

for pattern in patterns:

    discovered = unittest.TestLoader().discover(
        start_dir="/ci-tests",
        pattern=pattern,
    )

    count = discovered.countTestCases()

    if count == 0:

        raise RuntimeError(
            f"No tests discovered for {pattern}"
        )

    print(f"{pattern}: {count} tests")

    suite.addTests(discovered)

print(f"\nTotal selected tests: {suite.countTestCases()}")

result = unittest.TextTestRunner(
    verbosity=2
).run(suite)

raise SystemExit(
    0 if result.wasSuccessful() else 1
)
'

echo "Offline regression checks completed."
