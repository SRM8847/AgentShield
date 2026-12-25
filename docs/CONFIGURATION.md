# AgentShield Runtime Configuration

AgentShield uses environment-based connection settings
to support local development and container deployment.

| Variable | Local default | Container value |
|---|---|---|
| AGENTSHIELD_GATEWAY_URL | http://127.0.0.1:8000 | http://gateway:8000 |
| AGENTSHIELD_OLLAMA_URL | http://127.0.0.1:11434 | http://ollama:11434 |
| AGENTSHIELD_OPA_URL | http://127.0.0.1:8181 | http://opa:8181 |
| AGENTSHIELD_DB_HOST | 127.0.0.1 | postgres |
| AGENTSHIELD_DB_PORT | 55432 | 5432 |
| AGENTSHIELD_CONFIG_DIR | ~/.config/agentshield | /run/agentshield |

Settings are validated when the application starts.

Database passwords and signing keys are not stored
in this configuration module.

The local token issuer and database initialization
scripts remain trusted host-side provisioning tools.

Container deployment will mount only the files required
by each runtime service.

Do not pass credentials inside service URLs.
