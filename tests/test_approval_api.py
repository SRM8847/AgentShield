import unittest

from uuid import uuid4
from unittest.mock import patch

import psycopg

from fastapi.testclient import TestClient

from app.gateway import app
from app.auth import Principal, require_principal
from app.policy import PolicyDecision


class TestApprovalAPI(unittest.TestCase):

    def setUp(self):

        self.identity = Principal("admin", "admin")

        app.dependency_overrides[require_principal] = (
            lambda: self.identity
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

        self.arguments = {
            "service_name": "authentication"
        }

        self.record = {
            "approval_id": self.approval_id,
            "requester": "admin",
            "tool_name": "simulate_service_restart",
            "arguments": self.arguments,
            "status": "approved",
            "decided_by": "approver"
        }

        store_patch = patch("app.approval_api.store")
        policy_patch = patch(
            "app.approval_api.evaluate_policy"
        )
        dispatch_patch = patch(
            "app.approval_api.dispatch_tool"
        )

        self.store = store_patch.start()
        self.policy = policy_patch.start()
        self.dispatch = dispatch_patch.start()

        self.addCleanup(store_patch.stop)
        self.addCleanup(policy_patch.stop)
        self.addCleanup(dispatch_patch.stop)

        self.store.get_request.return_value = self.record

        self.store.create_request.return_value = {
            **self.record,
            "status": "pending",
            "decided_by": None
        }

        self.store.decide.return_value = True
        self.store.consume.return_value = True

        self.policy.return_value = PolicyDecision(
            True, "authorized"
        )

        self.dispatch.return_value = {
            "status": "ok",
            "result": "Simulated restart"
        }

    def request_approval(self):

        return self.client.post(
            "/v1/approvals",
            json={
                "tool_name": "simulate_service_restart",
                "arguments": self.arguments
            }
        )

    def test_admin_creates_pending_approval(self):

        response = self.request_approval()

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.json()["approval"]["status"],
            "pending"
        )

        self.dispatch.assert_not_called()

    def test_viewer_cannot_request_approval(self):

        self.identity = Principal("viewer", "viewer")

        response = self.request_approval()

        self.assertEqual(response.status_code, 403)

        self.store.create_request.assert_not_called()

    def test_approver_can_review_approval(self):

        self.identity = Principal("approver", "approver")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_admin_cannot_approve(self):

        response = self.client.post(
            self.url + "/decision",
            json={"approve": True}
        )

        self.assertEqual(response.status_code, 403)

        self.store.decide.assert_not_called()

    def test_approver_can_approve(self):

        self.identity = Principal("approver", "approver")

        response = self.client.post(
            self.url + "/decision",
            json={"approve": True}
        )

        self.assertEqual(response.status_code, 200)

        self.store.decide.assert_called_once_with(
            self.approval_id,
            "approver",
            True
        )

    def test_pending_approval_cannot_execute(self):

        self.record["status"] = "pending"

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 409)

        self.dispatch.assert_not_called()

    def test_approved_operation_executes(self):

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 200)

        self.store.consume.assert_called_once_with(
            self.approval_id,
            "admin",
            "simulate_service_restart",
            self.arguments
        )

        self.dispatch.assert_called_once()

    def test_consumed_approval_cannot_execute(self):

        self.record["status"] = "consumed"

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 409)

        self.dispatch.assert_not_called()

    def test_failed_atomic_consumption_blocks_execution(self):

        self.store.consume.return_value = False

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 409)

        self.dispatch.assert_not_called()

    def test_policy_outage_blocks_execution(self):

        self.policy.return_value = PolicyDecision(
            False,
            "policy_unavailable",
            False
        )

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 503)

        self.store.consume.assert_not_called()
        self.dispatch.assert_not_called()

    def test_database_outage_blocks_execution(self):

        self.store.get_request.side_effect = (
            psycopg.OperationalError("Unavailable")
        )

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 503)

        self.dispatch.assert_not_called()

    def test_execution_argument_override_rejected(self):

        response = self.client.post(
            self.url + "/execute",
            json={
                "arguments": {
                    "service_name": "database"
                }
            }
        )

        self.assertEqual(response.status_code, 422)

        self.store.consume.assert_not_called()
        self.dispatch.assert_not_called()

    def test_different_requester_cannot_execute(self):

        self.identity = Principal(
            "other-admin", "admin"
        )

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 404)

        self.dispatch.assert_not_called()

    def test_approver_cannot_execute(self):

        self.identity = Principal("approver", "approver")

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 403)

        self.dispatch.assert_not_called()

    def test_invalid_approver_blocks_execution(self):

        self.record["decided_by"] = "admin"

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(response.status_code, 403)

        self.store.consume.assert_not_called()
        self.dispatch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
