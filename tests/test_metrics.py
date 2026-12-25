import unittest

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.audit import audit_event
from app.gateway import app

from app.metrics import GatewayMetrics


class TestGatewayMetrics(unittest.TestCase):

    def setUp(self):

        self.metrics = GatewayMetrics()

        metrics_patch = patch(
            "app.metrics.METRICS",
            self.metrics
        )

        writer_patch = patch(
            "app.audit._write_event"
        )

        metrics_patch.start()

        self.writer = writer_patch.start()

        self.addCleanup(metrics_patch.stop)
        self.addCleanup(writer_patch.stop)

    def rendered(self):

        return self.metrics.render().decode("utf-8")

    def test_http_request_counter(self):

        audit_event(
            "gateway",
            "http_request",
            route="tool_execution",
            method="POST",
            status_code=200,
            duration_ms=50,
            outcome="ok"
        )

        text = self.rendered()

        self.assertIn(
            'agentshield_http_requests_total'
            '{method="POST",route="tool_execution",'
            'status_code="200"} 1.0',
            text
        )

    def test_request_duration_histogram(self):

        audit_event(
            "gateway",
            "http_request",
            route="tool_execution",
            status_code=200,
            duration_ms=50
        )

        self.assertIn(
            'agentshield_http_request_duration_seconds_count'
            '{route="tool_execution"} 1.0',
            self.rendered()
        )

    def test_security_event_counter(self):

        audit_event(
            "gateway",
            "security_screening",
            outcome="denied",
            reason="sensitive_data_in_query"
        )

        text = self.rendered()

        self.assertIn(
            'agentshield_security_events_total'
            '{event="security_screening",'
            'outcome="denied",'
            'reason="sensitive_data_in_query"} 1.0',
            text
        )

    def test_approval_event_counter(self):

        audit_event(
            "gateway",
            "approval_outcome",
            action="approval_decide",
            outcome="approved"
        )

        self.assertIn(
            'agentshield_approval_events_total'
            '{action="approval_decide",'
            'outcome="approved"} 1.0',
            self.rendered()
        )

    def test_tool_outcome_counter(self):

        audit_event(
            "gateway",
            "tool_outcome",
            tool="get_service_status",
            outcome="ok"
        )

        self.assertIn(
            'tool="get_service_status"',
            self.rendered()
        )

    def test_sensitive_values_not_exposed(self):

        audit_event(
            "gateway",
            "security_screening",
            outcome="denied",
            reason="sensitive_data_in_query",
            token="synthetic-secret-token",
            query="alice@example.com"
        )

        text = self.rendered()

        self.assertNotIn(
            "synthetic-secret-token",
            text
        )

        self.assertNotIn(
            "alice@example.com",
            text
        )

    def test_agent_process_events_not_mixed_in(self):

        audit_event(
            "agent",
            "runtime_block",
            outcome="denied",
            reason="duplicate_tool_request"
        )

        self.assertNotIn(
            'reason="duplicate_tool_request"',
            self.rendered()
        )

    def test_metrics_endpoint_does_not_audit_scrapes(self):

        with TestClient(app) as client:

            response = client.get("/metrics")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "agentshield_http_requests",
            response.text
        )

        self.writer.assert_not_called()

    def test_live_http_denial_updates_metrics(self):

        with TestClient(app) as client:

            response = client.get("/v1/tools")

        self.assertEqual(response.status_code, 401)

        text = self.rendered()

        self.assertIn(
            'status_code="401"',
            text
        )

        self.assertIn(
            'reason="unauthenticated"',
            text
        )


if __name__ == "__main__":
    unittest.main()
