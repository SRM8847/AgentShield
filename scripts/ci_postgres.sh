#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

IMAGE="${1:-agentshield-app:ci}"

POSTGRES_IMAGE="pgvector/pgvector@sha256:e6d8e5e37ceb25639628e11ca011b90ff6f2b7beb9c2698b2575f3b0038a4c30"

SUFFIX="$(python3 -c 'import secrets; print(secrets.token_hex(6))')"

DB_NAME="agentshield-ci-db-${SUFFIX}"

DB_ID=""

export CI_DB_ADMIN_PASSWORD
export CI_DB_APPROVAL_PASSWORD

CI_DB_ADMIN_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"

CI_DB_APPROVAL_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"


cleanup() {

    if [[ -n "${DB_ID}" ]]; then

        docker rm -f -v "${DB_ID}" \
          >/dev/null 2>&1 || true

    fi

    unset CI_DB_ADMIN_PASSWORD
    unset CI_DB_APPROVAL_PASSWORD

    echo "Temporary CI database cleanup completed."
}

trap cleanup EXIT

trap 'exit 130' INT
trap 'exit 143' TERM


echo "Starting isolated PostgreSQL integration database."

DB_ID="$(
    POSTGRES_PASSWORD="${CI_DB_ADMIN_PASSWORD}" \
    docker run \
      --detach \
      --rm \
      --name "${DB_NAME}" \
      --label agentshield.environment=ci \
      --network none \
      --memory 512m \
      --pids-limit 128 \
      --tmpfs /var/lib/postgresql/data:rw,nosuid,nodev,size=256m \
      -e POSTGRES_PASSWORD \
      -e POSTGRES_USER=postgres \
      -e POSTGRES_DB=agentshield \
      "${POSTGRES_IMAGE}" \
      postgres \
      -p 55432 \
      -c listen_addresses=127.0.0.1
)"


READY=0

for attempt in $(seq 1 30); do

    if docker exec "${DB_ID}" \
        pg_isready \
          -h 127.0.0.1 \
          -p 55432 \
          -U postgres \
          -d agentshield \
          >/dev/null 2>&1; then

        READY=1
        break

    fi

    sleep 1

done

if [[ "${READY}" != "1" ]]; then

    echo "CI database readiness check failed."
    exit 1

fi

echo "Temporary PostgreSQL database is ready."


docker run --rm -i \
  --network "container:${DB_ID}" \
  --read-only \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  --tmpfs /tmp:rw,nosuid,nodev,size=128m \
  --memory 1g \
  --pids-limit 128 \
  -e CI_DB_ADMIN_PASSWORD \
  -e CI_DB_APPROVAL_PASSWORD \
  -e HOME=/tmp/ci-home \
  -e AGENTSHIELD_CONFIG_DIR=/tmp/ci-home/.config/agentshield \
  -e AGENTSHIELD_DB_HOST=127.0.0.1 \
  -e AGENTSHIELD_DB_PORT=55432 \
  -e AGENTSHIELD_AUDIT_DIR=/tmp/ci-audit \
  --mount "type=bind,source=${ROOT}/scripts/init_approvals.py,target=/ci-source/init_approvals.py,readonly" \
  --mount "type=bind,source=${ROOT}/migrations,target=/ci-source/migrations,readonly" \
  --mount "type=bind,source=${ROOT}/tests,target=/ci-tests,readonly" \
  --entrypoint python \
  "${IMAGE}" \
  - <<'PY'

import os
import shutil
import subprocess
import sys
import unittest

from pathlib import Path


os.umask(0o077)

working_dir = Path("/tmp/ci-bootstrap")

scripts_dir = working_dir / "scripts"

scripts_dir.mkdir(parents=True)

shutil.copy2(
    "/ci-source/init_approvals.py",
    scripts_dir / "init_approvals.py",
)

shutil.copytree(
    "/ci-source/migrations",
    working_dir / "migrations",
)

config_dir = (
    Path.home()
    / ".config"
    / "agentshield"
)

config_dir.mkdir(parents=True)

admin_password = os.environ.pop(
    "CI_DB_ADMIN_PASSWORD"
)

approval_password = os.environ.pop(
    "CI_DB_APPROVAL_PASSWORD"
)

dotenv_path = working_dir / ".env"

dotenv_path.write_text(
    "AGENTSHIELD_DB_ADMIN_PASSWORD="
    + admin_password
    + "\n"
)

password_path = (
    config_dir / "db-approval-password"
)

password_path.write_text(
    approval_password
)

dotenv_path.chmod(0o600)
password_path.chmod(0o600)

try:

    subprocess.run(
        [
            sys.executable,
            str(scripts_dir / "init_approvals.py"),
        ],
        check=True,
    )

    import psycopg

    with psycopg.connect(
        host="127.0.0.1",
        port=55432,
        user="postgres",
        dbname="agentshield",
        password=admin_password,
        connect_timeout=5,
    ) as conn:

        with conn.cursor() as cur:

            migration = (
                working_dir
                / "migrations"
                / "002_documents.sql"
            ).read_text()

            cur.execute(migration)

            cur.execute(
                "SELECT COUNT(*) FROM documents"
            )

            count = cur.fetchone()[0]

            assert count == 0, (
                "Expected an empty CI documents table."
            )

    print("Document schema initialized without embeddings.")

finally:

    dotenv_path.unlink(missing_ok=True)

del admin_password
del approval_password

print("\nRunning PostgreSQL integration tests.")

suite = unittest.TestLoader().discover(
    start_dir="/ci-tests",
    pattern="test_approvals.py",
)

if suite.countTestCases() == 0:

    raise RuntimeError(
        "No approval integration tests discovered."
    )

result = unittest.TextTestRunner(
    verbosity=2,
).run(suite)

if not result.wasSuccessful():

    raise SystemExit(1)


os.environ["AGENTSHIELD_EPHEMERAL_CI"] = "1"

concurrency_suite = unittest.TestLoader().discover(
    start_dir="/ci-tests/integration",
    pattern="test_approval_concurrency.py",
)

if concurrency_suite.countTestCases() == 0:

    raise RuntimeError(
        "No concurrency integration tests discovered."
    )

concurrency_result = unittest.TextTestRunner(
    verbosity=2,
).run(concurrency_suite)

if not concurrency_result.wasSuccessful():

    raise SystemExit(1)

print("\\nPostgreSQL integration tests passed.")


PY

echo "Database integration checks completed."

