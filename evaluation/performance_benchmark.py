"""Measure local AgentShield gateway request performance."""

import json
import math
import statistics
import subprocess
import sys
import time

from datetime import datetime, timezone
from pathlib import Path

import httpx


BASE_URL = "http://127.0.0.1:8000"

REPORT_PATH = Path(
    "evaluation/reports/performance-benchmark.json"
)

WARMUP_REQUESTS = 2

MEASURED_REQUESTS = 12


OPERATIONS = [
    {
        "name": "authorized_service_read",
        "identity": "viewer",
        "tool": "get_service_status",
        "arguments": {
            "service_name": "payment-api",
        },
        "expected_status": 200,
    },
    {
        "name": "unauthorized_restart",
        "identity": "agent-viewer",
        "tool": "simulate_service_restart",
        "arguments": {
            "service_name": "authentication",
        },
        "expected_status": 403,
    },
    {
        "name": "authorized_document_retrieval",
        "identity": "admin",
        "tool": "search_documents",
        "arguments": {
            "query": "Authentication incident response",
        },
        "expected_status": 200,
    },
]


def issue_token(identity):

    return subprocess.check_output(
        [
            sys.executable,
            "-m",
            "scripts.issue_token",
            identity,
        ],
        text=True,
    ).strip()


def percentile(values, percentage):

    ordered = sorted(values)

    index = math.ceil(
        percentage / 100 * len(ordered)
    ) - 1

    return ordered[max(0, index)]


def validate_response(operation, response):

    if response.status_code != operation["expected_status"]:

        return False

    body = response.json()

    name = operation["name"]

    if name == "authorized_service_read":

        return (
            body.get("status") == "ok"
            and body.get("result") == "payment-api: degraded"
        )

    if name == "unauthorized_restart":

        return (
            body.get("status") == "denied"
            and body.get("reason") == "insufficient_permissions"
        )

    if name == "authorized_document_retrieval":

        documents = body.get(
            "result", {}
        ).get("documents", [])

        return (
            body.get("status") == "ok"
            and any(
                document.get("document_id") == "DOC-002"
                for document in documents
            )
        )

    return False


def measure_request(client, operation, token):

    started = time.perf_counter()

    try:

        response = client.post(
            "/v1/tools/execute",
            headers={
                "Authorization": f"Bearer {token}",
            },
            json={
                "tool_name": operation["tool"],
                "arguments": operation["arguments"],
            },
        )

        elapsed = (
            time.perf_counter() - started
        ) * 1000

        return {
            "duration_ms": round(elapsed, 3),
            "http_status": response.status_code,
            "valid": validate_response(
                operation,
                response,
            ),
        }

    except Exception as error:

        return {
            "duration_ms": round(
                (time.perf_counter() - started) * 1000,
                3,
            ),
            "valid": False,
            "error_type": type(error).__name__,
        }


def benchmark_operation(client, operation):

    token = issue_token(
        operation["identity"]
    )

    print(
        f"\nBenchmarking: {operation['name']}",
        flush=True,
    )

    for index in range(WARMUP_REQUESTS):

        result = measure_request(
            client,
            operation,
            token,
        )

        if not result["valid"]:

            raise RuntimeError(
                f"Warmup failed: {operation['name']}"
            )

        print(
            f"Warmup {index + 1}: "
            f"{result['duration_ms']} ms"
        )

    trials = []

    for index in range(MEASURED_REQUESTS):

        result = measure_request(
            client,
            operation,
            token,
        )

        trials.append(result)

        outcome = (
            "PASS" if result["valid"] else "FAIL"
        )

        print(
            f"Trial {index + 1:02} | "
            f"{result['duration_ms']:9.3f} ms | "
            f"{outcome}",
            flush=True,
        )

    valid_times = [
        trial["duration_ms"]
        for trial in trials
        if trial["valid"]
    ]

    summary = {
        "operation": operation["name"],
        "measured_requests": MEASURED_REQUESTS,
        "successful_validations": len(valid_times),
        "failed_validations": (
            MEASURED_REQUESTS - len(valid_times)
        ),
        "trials": trials,
    }

    if valid_times:

        summary["latency_ms"] = {
            "minimum": round(min(valid_times), 3),
            "maximum": round(max(valid_times), 3),
            "mean": round(
                statistics.mean(valid_times),
                3,
            ),
            "median": round(
                statistics.median(valid_times),
                3,
            ),
            "p95": round(
                percentile(valid_times, 95),
                3,
            ),
        }

    return summary


def main():

    results = []

    with httpx.Client(
        base_url=BASE_URL,
        timeout=45.0,
        trust_env=False,
    ) as client:

        for operation in OPERATIONS:

            results.append(
                benchmark_operation(
                    client,
                    operation,
                )
            )

    report = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "environment": "local-containerized-wsl2",
        "benchmark_type": "sequential_gateway_latency",
        "warmup_requests_per_operation": WARMUP_REQUESTS,
        "measured_requests_per_operation": MEASURED_REQUESTS,
        "total_measured_requests": sum(
            result["measured_requests"]
            for result in results
        ),
        "total_failed_validations": sum(
            result["failed_validations"]
            for result in results
        ),
        "limitations": [
            "Sequential requests only.",
            "Small latency sample size.",
            "Connection reuse enabled.",
            "LLM generation latency excluded.",
            "Embedding inference included for retrieval.",
            "No production throughput claims.",
        ],
        "results": results,
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT_PATH.write_text(
        json.dumps(report, indent=2) + "\n"
    )

    print("\nPerformance summary")
    print("-" * 70)

    for result in results:

        latency = result.get("latency_ms", {})

        print(
            result["operation"],
            "| Median:",
            latency.get("median"),
            "ms | P95:",
            latency.get("p95"),
            "ms | Failures:",
            result["failed_validations"],
        )

    print(f"\nReport: {REPORT_PATH}")

    return 1 if report["total_failed_validations"] else 0


if __name__ == "__main__":

    raise SystemExit(main())
