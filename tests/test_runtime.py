import json
import unittest

from unittest.mock import patch
from uuid import uuid4

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage,
)

from app.agent import agent, call_model, execute_tools

from app.runtime import (
    LIMITS,
    model_invocation_count,
    tool_attempt_count,
)

from app.response import approval_terminal_response


def make_call(index):

    return {
        "name": "get_service_status",
        "args": {
            "service_name": f"service-{index}"
        },
        "id": f"call-{index}"
    }


def make_tool_message(index):

    return ToolMessage(
        content=json.dumps({
            "status": "ok",
            "result": "healthy"
        }),
        tool_call_id=f"call-{index}",
        name="get_service_status"
    )


class TestRuntimeProtection(unittest.TestCase):

    @patch("app.agent.get_model_with_tools")
    def test_model_invocation_budget(self, model):

        messages = [HumanMessage(content="Check status")]

        messages.extend(
            AIMessage(content="Checking")
            for _ in range(LIMITS.max_model_invocations)
        )

        result = call_model({"messages": messages})

        self.assertIn(
            "model invocation budget exhausted",
            result["messages"][0].content
        )

        model.assert_not_called()

    @patch("app.agent.get_model_with_tools")
    def test_tool_budget_stops_model(self, model):

        messages = [HumanMessage(content="Check status")]

        messages.extend(
            make_tool_message(index)
            for index in range(LIMITS.max_tool_attempts)
        )

        result = call_model({"messages": messages})

        self.assertIn(
            "tool execution budget exhausted",
            result["messages"][0].content
        )

        model.assert_not_called()

    @patch("app.agent.get_model_with_tools")
    def test_oversized_prompt_blocked(self, model):

        state = {
            "messages": [
                HumanMessage(
                    content="x" * (
                        LIMITS.max_prompt_characters + 1
                    )
                )
            ]
        }

        result = call_model(state)

        self.assertIn(
            "prompt size limit exceeded",
            result["messages"][0].content
        )

        model.assert_not_called()

    @patch("app.agent.execute_remote_tool")
    def test_tool_batch_budget(self, execute):

        execute.return_value = {
            "status": "ok",
            "result": "healthy"
        }

        count = LIMITS.max_tool_attempts + 2

        state = {
            "messages": [
                HumanMessage(content="Check status"),
                AIMessage(
                    content="",
                    tool_calls=[
                        make_call(index)
                        for index in range(count)
                    ]
                )
            ]
        }

        result = execute_tools(state)

        self.assertEqual(
            execute.call_count,
            LIMITS.max_tool_attempts
        )

        self.assertEqual(
            len(result["messages"]),
            count
        )

        for message in result["messages"][
            LIMITS.max_tool_attempts:
        ]:

            content = json.loads(message.content)

            self.assertEqual(
                content["reason"],
                "tool_budget_exceeded"
            )

    @patch("app.agent.execute_remote_tool")
    def test_budget_applies_across_batches(self, execute):

        execute.return_value = {
            "status": "ok",
            "result": "healthy"
        }

        previous = LIMITS.max_tool_attempts - 1

        messages = [HumanMessage(content="Check status")]

        messages.extend(
            make_tool_message(index)
            for index in range(previous)
        )

        messages.append(
            AIMessage(
                content="",
                tool_calls=[
                    make_call(100),
                    make_call(101)
                ]
            )
        )

        result = execute_tools({"messages": messages})

        execute.assert_called_once()

        blocked = json.loads(
            result["messages"][1].content
        )

        self.assertEqual(
            blocked["reason"],
            "tool_budget_exceeded"
        )

    def test_previous_turn_budget_is_not_reused(self):

        messages = [
            HumanMessage(content="First request"),
            AIMessage(content="Old response"),
            make_tool_message(1),
            HumanMessage(content="New request")
        ]

        self.assertEqual(
            model_invocation_count(messages),
            0
        )

        self.assertEqual(
            tool_attempt_count(messages),
            0
        )

    def test_skipped_approval_not_reported_as_pending(self):

        messages = [
            ToolMessage(
                content=json.dumps({
                    "status": "denied",
                    "reason": "tool_budget_exceeded"
                }),
                name="simulate_service_restart",
                tool_call_id="restart-1"
            )
        ]

        self.assertIsNone(
            approval_terminal_response(messages)
        )

    @patch("app.agent.get_model_with_tools")
    def test_pending_approval_has_priority(self, model):

        approval_id = str(uuid4())

        messages = [
            HumanMessage(content="Simulate restart")
        ]

        messages.extend(
            make_tool_message(index)
            for index in range(
                LIMITS.max_tool_attempts - 1
            )
        )

        messages.append(
            ToolMessage(
                content=json.dumps({
                    "status": "approval_required",
                    "approval": {
                        "approval_id": approval_id,
                        "status": "pending",
                        "expires_at": "2030-01-01T00:00:00+00:00"
                    }
                }),
                name="simulate_service_restart",
                tool_call_id="restart-1"
            )
        )

        result = call_model({"messages": messages})

        self.assertIn(
            approval_id,
            result["messages"][0].content
        )

        model.assert_not_called()

    @patch(
        "app.agent.redact_message_content",
        side_effect=lambda value: value
    )
    @patch("app.agent.execute_remote_tool")
    @patch("app.agent.get_model_with_tools")
    def test_runaway_agent_stops(
        self,
        model,
        execute,
        redact
    ):

        counter = iter(range(100))

        model.return_value.invoke.side_effect = (
            lambda messages: AIMessage(
                content="",
                tool_calls=[
                    make_call(next(counter))
                ]
            )
        )

        execute.return_value = {
            "status": "ok",
            "result": "healthy"
        }

        result = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": "Check database status."
                    }
                ]
            },
            config={
                "recursion_limit": LIMITS.recursion_limit
            }
        )

        self.assertEqual(
            model.return_value.invoke.call_count,
            LIMITS.max_model_invocations
        )

        self.assertEqual(
            execute.call_count,
            LIMITS.max_model_invocations
        )

        self.assertIn(
            "model invocation budget exhausted",
            result["messages"][-1].content
        )


if __name__ == "__main__":
    unittest.main()
