#!/usr/bin/env bash

set -euo pipefail

IMAGE="${1:-agentshield-app:dev}"

docker run --rm -i \
    --network none \
    --read-only \
    --tmpfs /tmp:rw,nosuid,nodev,noexec,size=64m \
    --cap-drop ALL \
    --security-opt no-new-privileges:true \
    --memory 1g \
    --cpus 2 \
    -e AGENTSHIELD_AUDIT_DIR=/tmp/agentshield-audit \
    --entrypoint python \
    "$IMAGE" - <<'PY'
import os
import spacy
from unittest.mock import patch

from pathlib import Path
from fastapi.testclient import TestClient

from app.dlp import redact_text
from app.gateway import app


assert os.getuid() == 1000

assert os.geteuid() != 0

print("Non-root execution: PASS")


source = Path("/opt/agentshield/app/agent.py")

assert source.exists()

assert not os.access(source, os.W_OK)

print("Protected application source: PASS")


credential_names = (
    "jwt-private.pem",
    "db-reader-password",
    "db-approval-password"
)

for directory in (
    Path.home() / ".config" / "agentshield",
    Path("/run/agentshield")
):

    for filename in credential_names:

        assert not (directory / filename).exists()

print("Runtime credentials absent: PASS")


spacy.load("en_core_web_sm")

print("spaCy model loading: PASS")


with patch(
    "requests.sessions.Session.request",
    side_effect=AssertionError("Unexpected external HTTP request")
) as external_request:

    result = redact_text(
        "Contact alice@example.com"
    )

    external_request.assert_not_called()

print("Offline domain validation: PASS")

assert "alice@example.com" not in result.text

assert result.count > 0

print("Offline DLP functionality: PASS")


with TestClient(app) as client:

    response = client.get("/health")

    assert response.status_code == 200

    print("FastAPI health endpoint: PASS")

    response = client.get("/v1/tools")

    assert response.status_code == 401

    print("Unauthenticated request rejection: PASS")

    response = client.get("/metrics")

    assert response.status_code == 200

    assert "agentshield_http_requests" in response.text

    print("Prometheus instrumentation: PASS")


print("\nAll container smoke tests passed.")
PY
