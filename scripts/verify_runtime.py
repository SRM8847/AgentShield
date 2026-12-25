import json
import subprocess
import sys

import httpx


COMPOSE = [
    "docker", "compose",
    "-f", "compose.yaml",
    "-f", "compose.runtime.yaml"
]

GATEWAY = "agentshield-gateway"

BACKEND_NETWORK = "agentshield_default"

AGENT_NETWORK = "agentshield_agent_network"


def run(command):

    result = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True
    )

    return result.stdout.strip()


def inspect_field(container, field):

    return json.loads(
        run([
            "docker",
            "inspect",
            "--format",
            "{{json ." + field + "}}",
            container
        ])
    )


def verify_gateway_configuration():

    host_config = inspect_field(
        GATEWAY,
        "HostConfig"
    )

    config = inspect_field(
        GATEWAY,
        "Config.User"
    )

    assert config == "1000:1000"

    assert host_config["ReadonlyRootfs"] is True

    assert host_config["Privileged"] is False

    assert "ALL" in host_config["CapDrop"]

    assert any(
        option.startswith("no-new-privileges")
        for option in host_config["SecurityOpt"]
    )

    assert host_config["Memory"] == 1073741824

    assert host_config["PidsLimit"] == 128

    mounts = inspect_field(
        GATEWAY,
        "Mounts"
    )

    credentials = {
        mount["Destination"]: mount["RW"]
        for mount in mounts
        if mount["Destination"].startswith(
            "/run/agentshield/"
        )
    }

    assert credentials == {
        "/run/agentshield/jwt-public.pem": False,
        "/run/agentshield/db-reader-password": False,
        "/run/agentshield/db-approval-password": False
    }

    networks = inspect_field(
        GATEWAY,
        "NetworkSettings.Networks"
    )

    assert set(networks) == {
        BACKEND_NETWORK,
        AGENT_NETWORK
    }

    print("Gateway container configuration: PASS")


RUNTIME_PROBE = r'''
import os
import socket
import sys
import tempfile

from pathlib import Path


mode = sys.argv[1]

assert os.getuid() == 1000
assert os.geteuid() == 1000

status = {}

for line in Path("/proc/self/status").read_text().splitlines():

    if ":" in line:

        key, value = line.split(":", 1)

        status[key] = value.strip()

assert int(status["CapEff"], 16) == 0

assert status["NoNewPrivs"] == "1"

assert os.statvfs("/").f_flag & os.ST_RDONLY

assert not os.access(
    "/opt/agentshield/app/agent.py",
    os.W_OK
)

assert not Path("/var/run/docker.sock").exists()

assert not Path("/run/docker.sock").exists()

with tempfile.TemporaryFile(dir="/tmp") as file:

    file.write(b"temporary storage check")

print(f"{mode}: runtime privilege restrictions PASS")


credentials = Path("/run/agentshield")

assert not (
    credentials / "jwt-private.pem"
).exists()

assert not (
    Path.home()
    / ".config"
    / "agentshield"
    / "jwt-private.pem"
).exists()

if mode == "gateway":

    expected = (
        "jwt-public.pem",
        "db-reader-password",
        "db-approval-password"
    )

    for name in expected:

        path = credentials / name

        assert path.exists()
        assert os.access(path, os.R_OK)
        assert not os.access(path, os.W_OK)

else:

    for name in (
        "jwt-public.pem",
        "jwt-private.pem",
        "db-reader-password",
        "db-approval-password"
    ):

        assert not (credentials / name).exists()

print(f"{mode}: credential restrictions PASS")


if mode == "agent":

    postgres_ip = sys.argv[2]

    opa_ip = sys.argv[3]

    targets = [
        ("gateway", 8000, True),
        ("ollama", 11434, True),
        ("postgres", 5432, False),
        ("opa", 8181, False),
        (postgres_ip, 5432, False),
        (opa_ip, 8181, False)
    ]

    for host, port, expected in targets:

        try:

            with socket.create_connection(
                (host, port),
                timeout=2
            ):

                reachable = True

        except OSError:

            reachable = False

        assert reachable == expected, (
            f"Unexpected connectivity: {host}:{port}"
        )

        print(
            f"Connectivity {host}:{port}: "
            f"{'allowed' if reachable else 'blocked'} PASS"
        )
'''


def backend_ip(container):

    networks = inspect_field(
        container,
        "NetworkSettings.Networks"
    )

    address = networks[BACKEND_NETWORK]["IPAddress"]

    assert address

    return address


def verify_workload_runtime():

    print(
        run([
            "docker", "exec",
            GATEWAY,
            "python", "-c",
            RUNTIME_PROBE,
            "gateway"
        ])
    )

    postgres_ip = backend_ip(
        "agentshield-postgres"
    )

    opa_ip = backend_ip(
        "agentshield-opa"
    )

    print(
        run(
            COMPOSE + [
                "run",
                "--rm",
                "--no-deps",
                "-T",
                "--entrypoint", "python",
                "agent",
                "-c", RUNTIME_PROBE,
                "agent",
                postgres_ip,
                opa_ip
            ]
        )
    )


def issue_token(subject):

    return run([
        sys.executable,
        "-m",
        "scripts.issue_token",
        subject
    ])


def verify_approval_boundary():

    tokens = {
        name: issue_token(name)
        for name in (
            "agent-admin",
            "agent-viewer",
            "admin",
            "approver"
        )
    }

    with httpx.Client(
        base_url="http://127.0.0.1:8000",
        timeout=10.0,
        trust_env=False
    ) as client:

        def request(
            method,
            path,
            subject,
            expected,
            **kwargs
        ):

            response = client.request(
                method,
                path,
                headers={
                    "Authorization":
                        "Bearer " + tokens[subject]
                },
                **kwargs
            )

            assert response.status_code == expected, (
                f"{subject}: expected HTTP {expected}, "
                f"received {response.status_code}"
            )

            return response

        operation = {
            "tool_name": "simulate_service_restart",
            "arguments": {
                "service_name": "authentication"
            }
        }

        request(
            "POST",
            "/v1/approvals",
            "agent-viewer",
            403,
            json=operation
        )

        print("Viewer workload restriction: PASS")

        response = request(
            "POST",
            "/v1/approvals",
            "agent-admin",
            201,
            json=operation
        )

        approval = response.json()["approval"]

        assert approval["status"] == "pending"

        url = (
            "/v1/approvals/"
            + approval["approval_id"]
        )

        print("Agent approval request: PASS")

        request(
            "GET",
            url,
            "agent-admin",
            403
        )

        print("Agent approval review blocked: PASS")

        request(
            "POST",
            url + "/decision",
            "agent-admin",
            403,
            json={"approve": True}
        )

        print("Agent approval decision blocked: PASS")

        request(
            "POST",
            url + "/execute",
            "agent-admin",
            403
        )

        print("Agent execution before approval blocked: PASS")

        response = request(
            "GET",
            url,
            "approver",
            200
        )

        record = response.json()["approval"]

        assert record["requester"] == "admin"

        assert record["tool_name"] == operation["tool_name"]

        assert record["arguments"] == operation["arguments"]

        print("Human ownership and operation binding: PASS")

        request(
            "POST",
            url + "/decision",
            "approver",
            200,
            json={"approve": True}
        )

        print("Independent human approval: PASS")

        request(
            "POST",
            url + "/execute",
            "agent-admin",
            403
        )

        print("Agent execution after approval blocked: PASS")

        response = request(
            "POST",
            url + "/execute",
            "admin",
            200
        )

        assert response.json()["status"] == "ok"

        print("Human-authorized simulated execution: PASS")

        request(
            "POST",
            url + "/execute",
            "admin",
            409
        )

        print("Consumed approval replay rejected: PASS")


def verify_monitoring():

    response = httpx.get(
        "http://127.0.0.1:9090/api/v1/query",
        params={
            "query": 'up{job="agentshield"}'
        },
        timeout=5.0,
        trust_env=False
    )

    response.raise_for_status()

    result = response.json()["data"]["result"]

    assert result

    assert all(
        sample["value"][1] == "1"
        for sample in result
    )

    print("Prometheus gateway availability: PASS")


def main():

    verify_gateway_configuration()

    verify_workload_runtime()

    verify_approval_boundary()

    verify_monitoring()

    print("\nAll runtime security verification checks passed.")


if __name__ == "__main__":
    main()
