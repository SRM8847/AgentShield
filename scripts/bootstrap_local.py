import argparse
import os
import secrets
import stat
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

CONFIG = Path.home() / ".config" / "agentshield"

STATE = (
    Path.home()
    / ".local"
    / "state"
    / "agentshield"
)

FILES = {
    "environment": ROOT / ".env",
    "private_key": CONFIG / "jwt-private.pem",
    "public_key": CONFIG / "jwt-public.pem",
    "reader_password": CONFIG / "db-reader-password",
    "approval_password": CONFIG / "db-approval-password",
    "grafana_environment": CONFIG / "grafana.env",
}

AUDIT_DIRECTORIES = [
    STATE / "container-gateway",
    STATE / "container-agent",
]


def write_exclusive(path, content):

    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600
    )

    with os.fdopen(descriptor, "wb") as handle:
        handle.write(content)


def generate_key_pair():

    private_key = subprocess.run(
        [
            "openssl",
            "genpkey",
            "-algorithm",
            "RSA",
            "-pkeyopt",
            "rsa_keygen_bits:2048"
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ).stdout

    public_key = subprocess.run(
        ["openssl", "pkey", "-pubout"],
        input=private_key,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
    ).stdout

    return private_key, public_key


def check_configuration():

    problems = []

    for name, path in FILES.items():

        if path.is_symlink() or not path.is_file():
            problems.append(f"{name}: missing or unsafe file")
            continue

        metadata = path.stat()

        if metadata.st_uid != os.getuid():
            problems.append(f"{name}: unexpected owner")

        if stat.S_IMODE(metadata.st_mode) & 0o077:
            problems.append(f"{name}: excessive permissions")

        if metadata.st_size == 0:
            problems.append(f"{name}: empty file")

    for directory in AUDIT_DIRECTORIES:

        if directory.is_symlink() or not directory.is_dir():
            problems.append(
                f"{directory.name}: missing or unsafe directory"
            )

        elif directory.stat().st_uid != os.getuid():
            problems.append(
                f"{directory.name}: unexpected owner"
            )

    if problems:

        for problem in problems:
            print("FAIL:", problem)

        return False

    derived_public_key = subprocess.run(
        [
            "openssl",
            "pkey",
            "-in",
            str(FILES["private_key"]),
            "-pubout",
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ).stdout

    if (
        derived_public_key.strip()
        != FILES["public_key"].read_bytes().strip()
    ):
        print("FAIL: RSA key pair does not match.")
        return False

    print("Credential files: PASS")
    print("Credential permissions: PASS")
    print("RSA signing key pair: PASS")
    print("Audit directories: PASS")

    return True


def initialize():

    existing = [
        name
        for name, path in FILES.items()
        if path.exists() or path.is_symlink()
    ]

    if existing:

        if len(existing) == len(FILES):

            print(
                "Existing configuration detected. "
                "No credentials will be overwritten."
            )

            return check_configuration()

        print(
            "Incomplete existing configuration detected. "
            "Initialization refused."
        )

        return False

    private_key, public_key = generate_key_pair()

    admin_password = secrets.token_hex(32)
    reader_password = secrets.token_hex(32)
    approval_password = secrets.token_hex(32)
    grafana_password = secrets.token_hex(32)

    CONFIG.mkdir(
        parents=True,
        exist_ok=True,
        mode=0o700
    )

    for directory in AUDIT_DIRECTORIES:

        directory.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700
        )

    content = {
        "environment": (
            f"AGENTSHIELD_DB_ADMIN_PASSWORD={admin_password}\n"
        ).encode(),
        "private_key": private_key,
        "public_key": public_key,
        "reader_password": reader_password.encode() + b"\n",
        "approval_password": approval_password.encode() + b"\n",
        "grafana_environment": (
            f"GF_SECURITY_ADMIN_PASSWORD={grafana_password}\n"
        ).encode(),
    }

    for name, path in FILES.items():

        write_exclusive(path, content[name])

    print("Local configuration initialized.")

    return check_configuration()


def main():

    parser = argparse.ArgumentParser(
        description="AgentShield local credential provisioning"
    )

    actions = parser.add_mutually_exclusive_group(
        required=True
    )

    actions.add_argument(
        "--initialize",
        action="store_true"
    )

    actions.add_argument(
        "--check",
        action="store_true"
    )

    args = parser.parse_args()

    if os.getuid() != 1000 or os.getgid() != 1000:

        print(
            "Current container bind mounts require "
            "UID and GID 1000."
        )

        return 1

    try:

        if args.initialize:
            success = initialize()
        else:
            success = check_configuration()

    except (OSError, subprocess.SubprocessError):

        print(
            "Configuration operation failed. "
            "Existing credentials were not overwritten."
        )

        return 1

    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
