import unittest
from unittest.mock import patch

import httpx

from app.auth import Principal
from app.registry import TOOL_REGISTRY
from app.policy import evaluate_policy, OPA_URL


class TestPolicyClient(unittest.TestCase):

    def setUp(self):

        self.principal = Principal(
            subject="viewer",
            role="viewer"
        )

        self.spec = TOOL_REGISTRY["get_service_status"]

    def response(self, status=200, body=None):

        return httpx.Response(
            status,
            json=body,
            request=httpx.Request("POST", OPA_URL)
        )

    @patch("app.policy.httpx.post")
    def test_allow(self, mock_post):

        mock_post.return_value = self.response(
            body={
                "result": {
                    "allow": True,
                    "reason": "authorized"
                }
            }
        )

        decision = evaluate_policy(
            self.principal,
            self.spec
        )

        self.assertTrue(decision.allow)
        self.assertTrue(decision.available)

        payload = mock_post.call_args.kwargs["json"]

        self.assertEqual(
            payload["input"]["subject"]["role"],
            "viewer"
        )

    @patch("app.policy.httpx.post")
    def test_deny(self, mock_post):

        mock_post.return_value = self.response(
            body={
                "result": {
                    "allow": False,
                    "reason": "insufficient_permissions"
                }
            }
        )

        decision = evaluate_policy(
            self.principal,
            self.spec
        )

        self.assertFalse(decision.allow)
        self.assertTrue(decision.available)

    @patch("app.policy.httpx.post")
    def test_timeout(self, mock_post):

        mock_post.side_effect = httpx.ReadTimeout(
            "Policy service timeout"
        )

        decision = evaluate_policy(
            self.principal,
            self.spec
        )

        self.assertFalse(decision.allow)
        self.assertFalse(decision.available)

    @patch("app.policy.httpx.post")
    def test_http_error(self, mock_post):

        mock_post.return_value = self.response(
            status=500,
            body={}
        )

        decision = evaluate_policy(
            self.principal,
            self.spec
        )

        self.assertFalse(decision.available)

    @patch("app.policy.httpx.post")
    def test_undefined_decision(self, mock_post):

        mock_post.return_value = self.response(body={})

        decision = evaluate_policy(
            self.principal,
            self.spec
        )

        self.assertFalse(decision.allow)
        self.assertFalse(decision.available)

    @patch("app.policy.httpx.post")
    def test_invalid_boolean(self, mock_post):

        mock_post.return_value = self.response(
            body={
                "result": {
                    "allow": "true",
                    "reason": "authorized"
                }
            }
        )

        decision = evaluate_policy(
            self.principal,
            self.spec
        )

        self.assertFalse(decision.allow)

    @patch("app.policy.httpx.post")
    def test_inconsistent_reason(self, mock_post):

        mock_post.return_value = self.response(
            body={
                "result": {
                    "allow": True,
                    "reason": "insufficient_permissions"
                }
            }
        )

        decision = evaluate_policy(
            self.principal,
            self.spec
        )

        self.assertFalse(decision.allow)

    @patch("app.policy.httpx.post")
    def test_invalid_json(self, mock_post):

        mock_post.return_value = httpx.Response(
            200,
            text="not-json",
            request=httpx.Request("POST", OPA_URL)
        )

        decision = evaluate_policy(
            self.principal,
            self.spec
        )

        self.assertFalse(decision.available)


if __name__ == "__main__":
    unittest.main()
