import unittest

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
)

from app.response import (
    AgentResponseError,
    require_final_text,
)


class TestAgentResponse(unittest.TestCase):

    def test_valid_response(self):

        messages = [
            AIMessage(content="Service is healthy.")
        ]

        self.assertEqual(
            require_final_text(messages),
            "Service is healthy."
        )

    def test_empty_response(self):

        with self.assertRaises(AgentResponseError):
            require_final_text([
                AIMessage(content="")
            ])

    def test_whitespace_response(self):

        with self.assertRaises(AgentResponseError):
            require_final_text([
                AIMessage(content="   ")
            ])

    def test_empty_history(self):

        with self.assertRaises(AgentResponseError):
            require_final_text([])

    def test_incomplete_response(self):

        with self.assertRaises(AgentResponseError):
            require_final_text([
                HumanMessage(content="Check status.")
            ])

    def test_unresolved_tool_call(self):

        message = AIMessage(
            content="",
            tool_calls=[{
                "name": "get_service_status",
                "args": {
                    "service_name": "database"
                },
                "id": "test-call-1"
            }]
        )

        with self.assertRaises(AgentResponseError):
            require_final_text([message])

    def test_structured_text_response(self):

        message = AIMessage(
            content=[{
                "type": "text",
                "text": "Database is healthy."
            }]
        )

        self.assertEqual(
            require_final_text([message]),
            "Database is healthy."
        )


if __name__ == "__main__":
    unittest.main()
