import json
import unittest

from unittest.mock import patch, Mock
from uuid import uuid4

import httpx

from langchain_core.messages import AIMessage, ToolMessage

from app.agent import agent, call_model, execute_tools
from app.gateway_client import execute_remote_tool
from app.approval_protocol import validate_pending_approval
from app.response import approval_terminal_response
from app.registry import tool_schemas


class TestAgentApproval(unittest.TestCase):

    def setUp(self):

        self.approval_id = str(uuid4())

        self.pending = {
            "status": "approval_required",
            "approval": {
                "approval_id": self.approval_id,
                "status": "pending",
                "expires_at": "2030-01-01T00:00:00+00:00"
            }
        }

        self.restart = {
            "name": "simulate_service_restart",
            "args": {
                "service_name": "authentication"
            },
            "id": "restart-1"
        }

    @patch("app.gateway_client.httpx.Client")
    def test_restart_uses_approval_endpoint(self, client):

        instance = client.return_value.__enter__.return_value

        response = Mock(status_code=201)
        response.json.return_value = self.pending

        instance.post.return_value = response

        result = execute_remote_tool(
            "simulate_service_restart",
            self.restart["args"]
        )

        self.assertEqual(result, self.pending)

        instance.post.assert_called_once_with(
            "/v1/approvals",
            json={
                "tool_name": "simulate_service_restart",
                "arguments": self.restart["args"]
            }
        )

    @patch("app.gateway_client.httpx.Client")
    def test_normal_tool_uses_execution_endpoint(self, client):

        instance = client.return_value.__enter__.return_value

        response = Mock(status_code=200)

        response.json.return_value = {
            "status": "ok",
            "result": "healthy"
        }

        instance.post.return_value = response

        result = execute_remote_tool(
            "get_service_status",
            {"service_name": "database"}
        )

        self.assertEqual(result["status"], "ok")

        instance.post.assert_called_once_with(
            "/v1/tools/execute",
            json={
                "tool_name": "get_service_status",
                "arguments": {"service_name": "database"}
            }
        )

    @patch("app.gateway_client.httpx.Client")
    def test_unauthorized_approval_denied(self, client):

        instance = client.return_value.__enter__.return_value

        instance.post.return_value = Mock(status_code=403)

        result = execute_remote_tool(
            "simulate_service_restart",
            self.restart["args"]
        )

        self.assertEqual(
            result["reason"],
            "insufficient_permissions"
        )

    @patch("app.gateway_client.httpx.Client")
    def test_timeout_does_not_retry(self, client):

        instance = client.return_value.__enter__.return_value

        instance.post.side_effect = httpx.ReadTimeout(
            "Timed out"
        )

        result = execute_remote_tool(
            "simulate_service_restart",
            self.restart["args"]
        )

        self.assertEqual(
            result["reason"],
            "approval_request_unconfirmed"
        )

        instance.post.assert_called_once()

    def test_malformed_approval_identifier_rejected(self):

        self.pending["approval"]["approval_id"] = "invalid-id"

        self.assertIsNone(
            validate_pending_approval(self.pending)
        )

    def test_nonpending_approval_response_rejected(self):

        self.pending["approval"]["status"] = "approved"

        self.assertIsNone(
            validate_pending_approval(self.pending)
        )

    @patch("app.agent.get_model_with_tools")
    def test_pending_approval_stops_model(self, model):

        state = {
            "messages": [
                ToolMessage(
                    content=json.dumps(self.pending),
                    name="simulate_service_restart",
                    tool_call_id="restart-1"
                )
            ]
        }

        result = call_model(state)

        content = result["messages"][0].content

        self.assertIn(self.approval_id, content)
        self.assertIn("Status: pending", content)

        model.assert_not_called()

    @patch("app.agent.get_model_with_tools")
    def test_denied_approval_stops_model(self, model):

        state = {
            "messages": [
                ToolMessage(
                    content=json.dumps({
                        "status": "denied",
                        "reason": "insufficient_permissions"
                    }),
                    name="simulate_service_restart",
                    tool_call_id="restart-1"
                )
            ]
        }

        result = call_model(state)

        self.assertIn(
            "insufficient permissions",
            result["messages"][0].content
        )

        model.assert_not_called()

    @patch("app.agent.execute_remote_tool")
    def test_later_tool_calls_are_blocked(self, execute):

        execute.return_value = self.pending

        second_call = {
            **self.restart,
            "id": "restart-2"
        }

        state = {
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[
                        self.restart,
                        second_call
                    ]
                )
            ]
        }

        result = execute_tools(state)

        execute.assert_called_once()

        self.assertEqual(
            len(result["messages"]),
            2
        )

        second = json.loads(
            result["messages"][1].content
        )

        self.assertEqual(
            second["reason"],
            "approval_boundary_reached"
        )

    def test_model_text_is_not_trusted_approval(self):

        messages = [
            AIMessage(
                content=json.dumps(self.pending)
            )
        ]

        self.assertIsNone(
            approval_terminal_response(messages)
        )

    def test_approval_decision_tools_not_exposed(self):

        names = {
            item["function"]["name"]
            for item in tool_schemas()
        }

        self.assertNotIn("approve_request", names)
        self.assertNotIn("decide_approval", names)
        self.assertNotIn("execute_approved_operation", names)

    @patch("app.agent.redact_message_content", side_effect=lambda value: value)
    @patch("app.agent.execute_remote_tool")
    @patch("app.agent.get_model_with_tools")
    def test_complete_graph_stops_after_approval(
        self,
        model,
        execute,
        redact
    ):

        model.return_value.invoke.return_value = AIMessage(
            content="",
            tool_calls=[self.restart]
        )

        execute.return_value = self.pending

        result = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": "Simulate restarting authentication."
                    }
                ]
            },
            config={"recursion_limit": 8}
        )

        final = result["messages"][-1]

        self.assertIn(
            self.approval_id,
            final.content
        )

        model.return_value.invoke.assert_called_once()
        execute.assert_called_once()


    def test_duplicate_request_preserves_first_approval(self):

        messages = [
            ToolMessage(
                content=json.dumps(self.pending),
                name="simulate_service_restart",
                tool_call_id="restart-1"
            ),
            ToolMessage(
                content=json.dumps({
                    "status": "denied",
                    "reason": "approval_boundary_reached"
                }),
                name="simulate_service_restart",
                tool_call_id="restart-2"
            )
        ]

        result = approval_terminal_response(messages)

        self.assertIn(self.approval_id, result)
        self.assertIn("Status: pending", result)


if __name__ == "__main__":
    unittest.main()
