import json
import unittest

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch, Mock

from fastapi.testclient import TestClient

from langchain_core.messages import (
    AIMessage,
    ToolMessage,
)

from app.auth import Principal, require_principal
from app.gateway import app
from app.agent import call_model, execute_tools

from app.gateway_client import execute_remote_tool

from app.rate_limit import (
    RateRule,
    SlidingWindowLimiter,
)


class TestSlidingWindowLimiter(unittest.TestCase):

    def setUp(self):

        self.now = 0.0

        self.limiter = SlidingWindowLimiter(
            rules={
                "global": RateRule(4, 60),
                "tools": RateRule(2, 60),
                "catalog": RateRule(3, 60)
            },
            clock=lambda: self.now
        )

    def test_requests_within_limit_allowed(self):

        self.assertIsNone(
            self.limiter.check("viewer", "tools")
        )

        self.assertIsNone(
            self.limiter.check("viewer", "tools")
        )

    def test_excess_request_rejected(self):

        for _ in range(2):

            self.limiter.check("viewer", "tools")

        self.assertEqual(
            self.limiter.check("viewer", "tools"),
            60
        )

    def test_sliding_window_expires(self):

        for _ in range(2):

            self.limiter.check("viewer", "tools")

        self.now = 60.0

        self.assertIsNone(
            self.limiter.check("viewer", "tools")
        )

    def test_retry_after_calculated(self):

        for _ in range(2):

            self.limiter.check("viewer", "tools")

        self.now = 45.0

        self.assertEqual(
            self.limiter.check("viewer", "tools"),
            15
        )

    def test_identities_are_independent(self):

        for _ in range(2):

            self.limiter.check("viewer", "tools")

        self.assertIsNotNone(
            self.limiter.check("viewer", "tools")
        )

        self.assertIsNone(
            self.limiter.check("admin", "tools")
        )

    def test_global_limit_across_categories(self):

        for _ in range(2):

            self.limiter.check("admin", "tools")
            self.limiter.check("admin", "catalog")

        self.assertIsNotNone(
            self.limiter.check("admin", "catalog")
        )

    def test_blocked_requests_do_not_extend_window(self):

        for _ in range(2):

            self.limiter.check("viewer", "tools")

        self.now = 30.0

        self.limiter.check("viewer", "tools")

        self.now = 60.0

        self.assertIsNone(
            self.limiter.check("viewer", "tools")
        )

    def test_concurrent_request_limit(self):

        def request(_):

            return self.limiter.check(
                "admin",
                "tools"
            )

        with ThreadPoolExecutor(max_workers=8) as executor:

            results = list(
                executor.map(request, range(20))
            )

        allowed = sum(
            result is None for result in results
        )

        self.assertEqual(allowed, 2)


class TestRateLimitIntegration(unittest.TestCase):

    def test_http_429_and_retry_after(self):

        limiter = SlidingWindowLimiter(
            rules={
                "global": RateRule(10),
                "catalog": RateRule(2)
            }
        )

        app.dependency_overrides[require_principal] = (
            lambda: Principal("viewer", "viewer")
        )

        self.addCleanup(
            app.dependency_overrides.pop,
            require_principal,
            None
        )

        with patch("app.rate_limit.limiter", limiter):

            with TestClient(app) as client:

                self.assertEqual(
                    client.get("/v1/tools").status_code,
                    200
                )

                self.assertEqual(
                    client.get("/v1/tools").status_code,
                    200
                )

                response = client.get("/v1/tools")

                self.assertEqual(
                    response.status_code,
                    429
                )

                self.assertEqual(
                    response.json()["detail"],
                    "rate_limit_exceeded"
                )

                self.assertIn(
                    "Retry-After",
                    response.headers
                )

    def test_rate_limit_blocks_approval_creation(self):

        limiter = SlidingWindowLimiter(
            rules={
                "global": RateRule(10),
                "approval_create": RateRule(1)
            }
        )

        limiter.check("admin", "approval_create")

        app.dependency_overrides[require_principal] = (
            lambda: Principal("admin", "admin")
        )

        self.addCleanup(
            app.dependency_overrides.pop,
            require_principal,
            None
        )

        with patch("app.rate_limit.limiter", limiter):

            with patch("app.approval_api.store") as store:

                with TestClient(app) as client:

                    response = client.post(
                        "/v1/approvals",
                        json={
                            "tool_name":
                                "simulate_service_restart",
                            "arguments": {
                                "service_name":
                                    "authentication"
                            }
                        }
                    )

                self.assertEqual(
                    response.status_code,
                    429
                )

                store.create_request.assert_not_called()

    @patch("app.gateway_client.httpx.Client")
    def test_gateway_client_handles_429(self, client):

        instance = client.return_value.__enter__.return_value

        instance.post.return_value = Mock(
            status_code=429
        )

        result = execute_remote_tool(
            "get_service_status",
            {"service_name": "database"}
        )

        self.assertEqual(
            result["reason"],
            "rate_limit_exceeded"
        )

        instance.post.assert_called_once()

    @patch("app.agent.get_model_with_tools")
    def test_rate_limit_stops_model(self, model):

        result = call_model({
            "messages": [
                ToolMessage(
                    content=json.dumps({
                        "status": "denied",
                        "reason": "rate_limit_exceeded"
                    }),
                    tool_call_id="test-1",
                    name="get_service_status"
                )
            ]
        })

        self.assertIn(
            "gateway rate limit exceeded",
            result["messages"][0].content
        )

        model.assert_not_called()

    @patch("app.agent.execute_remote_tool")
    def test_rate_limit_stops_remaining_batch(self, execute):

        execute.return_value = {
            "status": "denied",
            "reason": "rate_limit_exceeded"
        }

        state = {
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "get_service_status",
                            "args": {
                                "service_name": "database"
                            },
                            "id": str(index)
                        }
                        for index in range(3)
                    ]
                )
            ]
        }

        result = execute_tools(state)

        execute.assert_called_once()

        for message in result["messages"][1:]:

            content = json.loads(message.content)

            self.assertEqual(
                content["reason"],
                "rate_limit_boundary_reached"
            )


if __name__ == "__main__":
    unittest.main()
