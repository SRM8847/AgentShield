# Local Installation Guide

## Prerequisites

- Linux or Ubuntu under WSL2.
- Python 3.12 with virtual environment support.
- Git.
- Docker Engine with Docker Compose v2.
- OpenSSL.
- curl.
- Internet access for initial dependency, image and model downloads.

The reference environment uses approximately
7.6 GiB of RAM available to WSL2.

A dedicated NVIDIA GPU is not required for the
selected local models.

The current application containers expect the
local development user to have UID and GID 1000.

## 1. Enter the Repository

Clone the repository and navigate into its root
directory.

Confirm the local user identity:

```bash
id -u
id -g
```

Both values should be 1000 for the current
container bind mount configuration.

## 2. Create the Python Environment

```bash
python3 -m venv .venv

source .venv/bin/activate

python -m pip install --no-deps -r requirements.lock.txt

python -m pip check
```

The locked dependency file includes the required
spaCy language model.

## 3. Generate Local Credentials

```bash
python -m scripts.bootstrap_local --initialize
```

Verify the resulting configuration:

```bash
python -m scripts.bootstrap_local --check
```

Credentials are stored in the repository's ignored
.env file and the user's private configuration
directory.

Existing credentials are not overwritten.

Do not reuse this initialization procedure as a
database credential rotation mechanism.

## 4. Start Infrastructure Dependencies

```bash
docker compose \
  -f compose.yaml \
  -f compose.runtime.yaml \
  up -d ollama opa postgres
```

Verify PostgreSQL readiness:

```bash
docker compose exec postgres \
  pg_isready -U postgres -d agentshield
```

Verify OPA:

```bash
curl -fsS http://127.0.0.1:8181/health
```

Continue only after both services are ready.

## 5. Download Local Models

```bash
docker compose exec ollama \
  ollama pull qwen2.5:3b

docker compose exec ollama \
  ollama pull all-minilm:l6-v2

docker compose exec ollama ollama list
```

Qwen is used for agent reasoning.

All-MiniLM is used for generating 384-dimensional
document and query embeddings.

## 6. Initialize PostgreSQL

Use the host development environment:

```bash
python -m scripts.seed_documents

python -m scripts.init_approvals
```

The initialization programs create the document
and approval schemas and configure restricted
application database roles.

## 7. Build the Application Image

```bash
docker build -t agentshield-app:dev .
```

The resulting runtime image uses a non-root
application account.

Package installation takes place during image
construction rather than application execution.

## 8. Start the Security Gateway

```bash
docker compose \
  -f compose.yaml \
  -f compose.runtime.yaml \
  up -d gateway
```

Verify gateway health:

```bash
curl -fsS http://127.0.0.1:8000/health
```

Expected response:

```json
{
  "status": "healthy",
  "service": "agentshield"
}
```

## 9. Run the AI Agent

Generate a short-lived workload credential:

```bash
export AGENTSHIELD_TOKEN="$(
  python -m scripts.issue_token agent-viewer
)"
```

Run the containerized agent:

```bash
docker compose \
  -f compose.yaml \
  -f compose.runtime.yaml \
  run --rm --no-deps \
  -e AGENTSHIELD_TOKEN \
  agent \
  "Check the status of payment-api."
```

Expected outcome:

The agent reports that the payment-api service
is degraded.

Run a knowledge retrieval request:

```bash
docker compose \
  -f compose.yaml \
  -f compose.runtime.yaml \
  run --rm --no-deps \
  -e AGENTSHIELD_TOKEN \
  agent \
  "Search the knowledge base for authentication incident response."
```

Remove the token from the shell environment
when testing is complete:

```bash
unset AGENTSHIELD_TOKEN
```

## 10. Start Monitoring

```bash
docker compose \
  -p agentshield-monitoring \
  -f compose.monitoring.yaml \
  up -d
```

Local interfaces:

| Component | Address |
|---|---|
| Gateway | http://127.0.0.1:8000 |
| Prometheus | http://127.0.0.1:9090 |
| Grafana | http://127.0.0.1:3000 |

Grafana uses the local administrator username
and the password generated in the protected
grafana.env file.

Do not publish that file or its contents.

The dashboard and Prometheus alert rules are
provisioned from repository configuration.

## 11. Stop the Environment

```bash
docker compose \
  -p agentshield-monitoring \
  -f compose.monitoring.yaml \
  stop

docker compose \
  -f compose.yaml \
  -f compose.runtime.yaml \
  stop
```

Stopping the services preserves existing model
weights and database volumes.

For permanent removal, review CLEANUP.md.

## Installation Limitations

This guide targets the reference Linux and WSL2
development environment.

The application Python base image and infrastructure
container images are digest-pinned.

Scanner container images are also digest-pinned.

Ollama models are referenced by model tags. These
tags may resolve to updated model artifacts in
future installations.

The local deployment is not intended for public
internet exposure.

A complete installation on an independent fresh
machine requires separate verification.
