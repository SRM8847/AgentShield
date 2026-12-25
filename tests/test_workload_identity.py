import unittest

from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from app.auth import (
    Principal,
    require_principal,
    DEMO_SUBJECTS
)

from app.gateway import app
from app.policy import PolicyDecision
from app.rate_limit import SlidingWindowLimiter


class TestWorkloadIdentity(unittest.TestCase):

    def setUp(self):

        self.principal = Principal(
            "agent-admin", "admin"
        )

        app.dependency_overrides[require_principal] = (
            lambda: self.principal
        )

        self.addCleanup(
            app.dependency_overrides.pop,
            require_principal,
            None
        )

        self.client = TestClient(app)

        self.addCleanup(self.client.close)

        self.approval_id = str(uuid4())

        self.url = (
            "/v1/approvals/" + self.approval_id
        )

        patches = {
            "store": patch("app.approval_api.store"),
            "policy": patch(
                "app.approval_api.evaluate_policy"
            ),
            "limiter": patch(
                "app.rate_limit.limiter",
                SlidingWindowLimiter()
            ),
            "writer": patch("app.audit._write_event")
        }

        for name, manager in patches.items():

            setattr(self, name, manager.start())

            self.addCleanup(manager.stop)

        self.policy.return_value = PolicyDecision(
            True, "authorized"
        )

        self.store.create_request.return_value = {
            "approval_id": self.approval_id,
            "status": "pending"
        }

    def create_request(self):

        return self.client.post(
            "/v1/approvals",
            json={
                "tool_name": "simulate_service_restart",
                "arguments": {
                    "service_name": "authentication"
                }
            }
        )

    def test_workload_subjects_are_distinct(self):

        self.assertEqual(
            DEMO_SUBJECTS["agent-admin"],
            "admin"
        )

        self.assertEqual(
            DEMO_SUBJECTS["agent-viewer"],
            "viewer"
        )

    def test_agent_request_owned_by_human(self):

        response = self.create_request()

        self.assertEqual(response.status_code, 201)

        self.store.create_request.assert_called_once_with(
            "admin",
            "simulate_service_restart",
            {"service_name": "authentication"}
        )

        self.assertEqual(
            self.policy.call_args.kwargs["requester"],
            "admin"
        )

    def test_agent_cannot_review(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

        self.store.get_request.assert_not_called()

    def test_agent_cannot_approve(self):

        response = self.client.post(
            self.url + "/decision",
            json={"approve": True}
        )

        self.assertEqual(response.status_code, 403)

        self.store.decide.assert_not_called()

    def test_agent_cannot_execute(self):

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 403)

        self.store.consume.assert_not_called()

    def test_agent_viewer_cannot_request(self):

        self.principal = Principal(
            "agent-viewer", "viewer"
        )

        response = self.create_request()

        self.assertEqual(response.status_code, 403)

        self.store.create_request.assert_not_called()

    def test_audit_distinguishes_workload_and_owner(self):

        response = self.create_request()

        self.assertEqual(response.status_code, 201)

        records = [
            call.args[1]
            for call in self.writer.call_args_list
        ]

        event = next(
            record
            for record in records
            if record["event"] == "approval_outcome"
        )

        self.assertEqual(
            event["subject"],
            "agent-admin"
        )

        self.assertEqual(
            event["requester"],
            "admin"
        )


if __name__ == "__main__":
    unittest.main()
