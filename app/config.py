import os
import re

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


def validate_base_url(value: str) -> str:

    try:

        parsed = urlsplit(value)

        port = parsed.port

    except ValueError:

        raise ValueError(
            "Invalid service URL configuration."
        ) from None

    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or parsed.path not in {"", "/"}
        or any(character.isspace() for character in value)
        or (port is not None and not 1 <= port <= 65535)
    ):

        raise ValueError(
            "Invalid service URL configuration."
        )

    return value.rstrip("/")


@dataclass(frozen=True)
class Settings:

    gateway_url: str

    ollama_url: str

    opa_url: str

    database_host: str

    database_port: int

    config_dir: Path

    @property
    def opa_decision_url(self) -> str:

        return (
            self.opa_url
            + "/v1/data/agentshield/authz/decision"
        )

    @property
    def embedding_url(self) -> str:

        return self.ollama_url + "/api/embed"


def load_settings(environ=None, home=None):

    env = os.environ if environ is None else environ

    home = Path.home() if home is None else Path(home)

    database_host = env.get(
        "AGENTSHIELD_DB_HOST",
        "127.0.0.1"
    )

    if not re.fullmatch(
        r"[A-Za-z0-9.-]+",
        database_host
    ):

        raise ValueError(
            "Invalid database host configuration."
        )

    try:

        database_port = int(
            env.get("AGENTSHIELD_DB_PORT", "55432")
        )

    except ValueError:

        raise ValueError(
            "Invalid database port configuration."
        ) from None

    if not 1 <= database_port <= 65535:

        raise ValueError(
            "Invalid database port configuration."
        )

    config_dir = Path(
        env.get(
            "AGENTSHIELD_CONFIG_DIR",
            str(home / ".config" / "agentshield")
        )
    ).expanduser()

    if not config_dir.is_absolute():

        raise ValueError(
            "Credential directory must be an absolute path."
        )

    return Settings(
        gateway_url=validate_base_url(
            env.get(
                "AGENTSHIELD_GATEWAY_URL",
                "http://127.0.0.1:8000"
            )
        ),
        ollama_url=validate_base_url(
            env.get(
                "AGENTSHIELD_OLLAMA_URL",
                "http://127.0.0.1:11434"
            )
        ),
        opa_url=validate_base_url(
            env.get(
                "AGENTSHIELD_OPA_URL",
                "http://127.0.0.1:8181"
            )
        ),
        database_host=database_host,
        database_port=database_port,
        config_dir=config_dir
    )


SETTINGS = load_settings()
