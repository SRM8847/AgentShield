import json
import unittest

from unittest.mock import patch

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage,
)

from app.agent import call_model, execute_tools

from app.operation_fingerprint import (
    operation_fingerprint,
    previous_operation_fingerprints,
)

from app.response import approval_terminal_response


def make_call(call_id, service="database"):

    return {
        "name": "get_service_status",
        "args": {
            "service_name": service
        },
        "id": call_id
    }


class TestOperationFingerprint(unittest.TestCase):

    def test_argument_order_does_not_change_fingerprint(self):

        first = operation_fingerprint(
            "example",
            {"a": 1, "b": 2}
        )

        second = operation_fingerprint(
            "example",
            {"b": 2, "a": 1}
        )

        self.assertEqual(first, second)

    def test_different_arguments_change_fingerprint(self):

        first = operation_fingerprint(
            "get_service_status",
            {"service_name": "database"}
        )

        second = operation_fingerprint(
            "get_service_status",
            {"service_name": "authentication"}
        )

        self.assertNotEqual(first, second)

    def test_different_tools_change_fingerprint(self):

        arguments = {
            "service_name": "database"
        }

        first = operation_fingerprint(
            "get_service_status",
            arguments
        )

        second = operation_fingerprint(
            "simulate_service_restart",
            arguments
        )

        self.assertNotEqual(first, second)

    def test_invalid_arguments_rejected(self):

        self.assertIsNone(
            operation_fingerprint(
                "example",
                {"value": float("nan")}
            )
        )

    def test_previous_turn_operations_not_reused(self):

        messages = [
            HumanMessage(content="First request"),
            AIMessage(
                content="",
                tool_calls=[make_call("1")]
            ),
            HumanMessage(content="New request")
        ]

        self.assertEqual(
            previous_operation_fingerprints(messages),
            set()
        )

    @patch("app.agent.execute_remote_tool")
    def test_duplicate_within_batch_blocked(self, execute):

        execute.return_value = {
            "status": "ok",
            "result": "healthy"
        }

        result = execute_tools({
            "messages": [
                HumanMessage(content="Check status"),
                AIMessage(
                    content="",
                    tool_calls=[
                        make_call("1"),
                        make_call("2")
                    ]
                )
            ]
        })

        execute.assert_called_once()

        blocked = json.loads(
            result["messages"][1].content
        )

        self.assertEqual(
            blocked["reason"],
            "duplicate_tool_request"
        )

    @patch("app.agent.execute_remote_tool")
    def test_duplicate_across_batches_blocked(self, execute):

        result = execute_tools({
            "messages": [
                HumanMessage(content="Check status"),
                AIMessage(
                    content="",
                    tool_calls=[make_call("1")]
                ),
                ToolMessage(
                    content='{"status":"ok"}',
                    tool_call_id="1",
                    name="get_service_status"
                ),
                AIMessage(
                    content="",
                    tool_calls=[make_call("2")]
                )
            ]
        })

        execute.assert_not_called()

        self.assertEqual(
            json.loads(
                result["messages"][0].content
            )["reason"],
            "duplicate_tool_request"
        )

    @patch("app.agent.execute_remote_tool")
    def test_distinct_operations_allowed(self, execute):

        execute.return_value = {
            "status": "ok",
            "result": "healthy"
        }

        execute_tools({
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[
                        make_call("1", "database"),
                        make_call("2", "authentication")
                    ]
                )
            ]
        })

        self.assertEqual(execute.call_count, 2)

    @patch("app.agent.execute_remote_tool")
    def test_remaining_batch_blocked_after_duplicate(
        self,
        execute
    ):

        execute.return_value = {"status": "ok"}

        result = execute_tools({
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[
                        make_call("1"),
                        make_call("2"),
                        make_call("3", "authentication")
                    ]
                )
            ]
        })

        execute.assert_called_once()

        last = json.loads(
            result["messages"][-1].content
        )

        self.assertEqual(
            last["reason"],
            "duplicate_boundary_reached"
        )

    @patch("app.agent.get_model_with_tools")
    def test_duplicate_stops_model(self, model):

        result = call_model({
            "messages": [
                ToolMessage(
                    content=json.dumps({
                        "status": "denied",
                        "reason": "duplicate_tool_request"
                    }),
                    tool_call_id="test",
                    name="get_service_status"
                )
            ]
        })

        self.assertIn(
            "duplicate tool request blocked",
            result["messages"][0].content
        )

        model.assert_not_called()

    def test_skipped_restart_not_reported_as_approval(self):

        messages = [
            ToolMessage(
                content=json.dumps({
                    "status": "denied",
                    "reason": "duplicate_boundary_reached"
                }),
                tool_call_id="restart-1",
                name="simulate_service_restart"
            )
        ]

        self.assertIsNone(
            approval_terminal_response(messages)
        )


if __name__ == "__main__":
    unittest.main()
