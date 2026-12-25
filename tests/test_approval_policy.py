import unittest

from unittest.mock import patch, Mock

from app.auth import Principal
from app.policy import evaluate_policy
from app.registry import TOOL_REGISTRY


class TestApprovalPolicy(unittest.TestCase):

    def setUp(self):
        self.spec = TOOL_REGISTRY[
            "simulate_service_restart"
        ]

    @patch("app.policy.httpx.post")
    def test_approval_action_forwarded(self, post):

        response = Mock()

        response.json.return_value = {
            "result": {
                "allow": True,
                "reason": "authorized"
            }
        }

        post.return_value = response

        result = evaluate_policy(
            Principal("approver", "approver"),
            self.spec,
            action="approval_decide",
            requester="admin"
        )

        payload = post.call_args.kwargs["json"]["input"]

        self.assertTrue(result.allow)
        self.assertEqual(payload["action"], "approval_decide")
        self.assertEqual(payload["subject"]["id"], "approver")
        self.assertEqual(payload["approval"]["requester"], "admin")

    @patch("app.policy.httpx.post")
    def test_unknown_action_rejected(self, post):

        result = evaluate_policy(
            Principal("admin", "admin"),
            self.spec,
            action="unknown_action"
        )

        self.assertFalse(result.allow)
        self.assertFalse(result.available)

        post.assert_not_called()

    @patch("app.policy.httpx.post")
    def test_missing_requester_rejected(self, post):

        result = evaluate_policy(
            Principal("admin", "admin"),
            self.spec,
            action="approval_execute"
        )

        self.assertFalse(result.allow)
        self.assertFalse(result.available)

        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
