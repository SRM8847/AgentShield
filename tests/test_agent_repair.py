import json
import unittest
from unittest.mock import patch

from langchain_core.messages import ToolMessage

from app.agent import call_model
from app.auth import Principal
from app.registry import dispatch_tool, tool_schemas


class TestAgentRepair(unittest.TestCase):

    def test_model_search_schema_is_simplified(self):

        schema = next(
            item["function"]
            for item in tool_schemas()
            if item["function"]["name"] == "search_documents"
        )

        properties = schema["parameters"]["properties"]

        self.assertIn("query", properties)
        self.assertNotIn("limit", properties)
        self.assertNotIn("role", properties)

    def test_malformed_limit_remains_rejected(self):

        result = dispatch_tool(
            "search_documents",
            {
                "query": "Authentication incident",
                "limit": {
                    "type": "integer",
                    "value": 1
                }
            },
            principal=Principal("viewer", "viewer")
        )

        self.assertEqual(result["status"], "denied")
        self.assertEqual(
            result["reason"],
            "invalid_arguments"
        )

    @patch("app.agent.get_model_with_tools")
    def test_repeated_invalid_arguments_stop_agent(
        self, mock_model
    ):

        content = json.dumps({
            "status": "denied",
            "reason": "invalid_arguments"
        })

        state = {
            "messages": [
                ToolMessage(
                    content=content,
                    tool_call_id="test-1"
                ),
                ToolMessage(
                    content=content,
                    tool_call_id="test-2"
                )
            ]
        }

        result = call_model(state)

        self.assertIn(
            "failed validation",
            result["messages"][0].content
        )

        mock_model.assert_not_called()


if __name__ == "__main__":
    unittest.main()
