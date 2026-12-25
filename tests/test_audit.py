import json
import stat
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.audit import (
    REQUEST_ID,
    RUN_ID,
    audit_event
)

from app.auth import (
    Principal,
    require_principal
)

from app.gateway import app
from app.audit_middleware import route_category


class TestSecurityAudit(unittest.TestCase):

    @patch("app.audit._write_event")
    def test_sensitive_fields_not_logged(self, write):

        audit_event(
            "agent",
            "tool_outcome",
            tool="search_documents",
            outcome="denied",
            prompt="private test prompt",
            token="private test token",
            arguments={"password": "private"},
            content="private document"
        )

        record = write.call_args.args[1]

        for key in (
            "prompt",
            "token",
            "arguments",
            "content"
        ):

            self.assertNotIn(key, record)

        self.assertEqual(
            record["tool"],
            "search_documents"
        )

    @patch("app.audit._write_event")
    def test_unrecognized_values_not_logged(self, write):

        audit_event(
            "agent",
            "tool_outcome",
            tool="unrecognized-secret",
            reason="unrecognized-secret"
        )

        record = write.call_args.args[1]

        self.assertNotIn("tool", record)
        self.assertNotIn("reason", record)

    @patch("app.audit._write_event")
    def test_request_correlation_id(self, write):

        request_id = str(uuid4())

        token = REQUEST_ID.set(request_id)

        try:

            audit_event(
                "gateway",
                "http_request"
            )

        finally:

            REQUEST_ID.reset(token)

        record = write.call_args.args[1]

        self.assertEqual(
            record["request_id"],
            request_id
        )

    @patch("app.audit._write_event")
    def test_agent_run_correlation(self, write):

        run_id = str(uuid4())

        token = RUN_ID.set(run_id)

        try:

            audit_event(
                "agent",
                "tool_outcome"
            )

        finally:

            RUN_ID.reset(token)

        record = write.call_args.args[1]

        self.assertEqual(
            record["run_id"],
            run_id
        )

    def test_json_log_file_and_permissions(self):

        with tempfile.TemporaryDirectory() as directory:

            with patch.dict(
                "os.environ",
                {"AGENTSHIELD_AUDIT_DIR": directory}
            ):

                audit_event(
                    "gateway",
                    "http_request",
                    status_code=403
                )

            path = (
                Path(directory)
                / "audit-gateway.jsonl"
            )

            record = json.loads(
                path.read_text().strip()
            )

            self.assertEqual(
                record["status_code"],
                403
            )

            self.assertEqual(
                stat.S_IMODE(path.stat().st_mode),
                0o600
            )

    def test_path_values_not_logged(self):

        self.assertEqual(
            route_category("/v1/approvals/private-value"),
            "approval_review"
        )

        self.assertEqual(
            route_category("/unknown/private-value"),
            "other"
        )

    @patch("app.audit_middleware.audit_event")
    def test_oversized_http_request_audited(self, audit):

        with TestClient(app) as client:

            response = client.post(
                "/v1/tools/execute",
                content=b"x" * 20000
            )

        self.assertEqual(response.status_code, 413)

        self.assertEqual(
            audit.call_args.kwargs["status_code"],
            413
        )

        self.assertEqual(
            audit.call_args.kwargs["outcome"],
            "denied"
        )

    @patch("app.audit_middleware.audit_event")
    def test_verified_identity_audited(self, audit):

        app.dependency_overrides[require_principal] = (
            lambda: Principal("viewer", "viewer")
        )

        self.addCleanup(
            app.dependency_overrides.pop,
            require_principal,
            None
        )

        with TestClient(app) as client:

            response = client.get("/v1/tools")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            audit.call_args.kwargs["subject"],
            "viewer"
        )

        self.assertEqual(
            audit.call_args.kwargs["role"],
            "viewer"
        )

    def test_server_generated_request_id(self):

        supplied = str(uuid4())

        with TestClient(app) as client:

            response = client.get(
                "/health",
                headers={
                    "X-Request-ID": supplied
                }
            )

        actual = response.headers["X-Request-ID"]

        UUID(actual)

        self.assertNotEqual(actual, supplied)

    @patch("app.audit._write_event")
    def test_logging_failure_does_not_crash_request(self, write):

        write.side_effect = OSError("Unavailable")

        audit_event(
            "gateway",
            "http_request"
        )


if __name__ == "__main__":
    unittest.main()
