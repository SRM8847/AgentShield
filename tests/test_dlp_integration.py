import unittest

from unittest.mock import patch

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
)

from app.agent import call_model
from app.dlp import DLPError
from app.retrieval import (
    RetrievalError,
    screen_documents,
)


class TestDLPIntegration(unittest.TestCase):

    @patch("app.agent.get_model_with_tools")
    def test_user_input_redacted_before_model(
        self, mock_model
    ):

        mock_model.return_value.invoke.return_value = (
            AIMessage(content="Safe answer.")
        )

        call_model({
            "messages": [
                HumanMessage(
                    content="Contact alice@example.com."
                )
            ]
        })

        messages = (
            mock_model.return_value
            .invoke.call_args.args[0]
        )

        human_message = messages[-1]

        self.assertNotIn(
            "alice@example.com",
            human_message.content
        )

        self.assertIn(
            "[REDACTED]",
            human_message.content
        )

    @patch("app.agent.get_model_with_tools")
    def test_model_output_redacted(self, mock_model):

        mock_model.return_value.invoke.return_value = (
            AIMessage(
                content="Contact alice@example.com."
            )
        )

        result = call_model({
            "messages": [
                HumanMessage(content="Check contact.")
            ]
        })

        content = result["messages"][0].content

        self.assertNotIn(
            "alice@example.com",
            content
        )

        self.assertIn("[REDACTED]", content)

    @patch("app.agent.get_model_with_tools")
    @patch("app.agent.redact_message_content")
    def test_input_dlp_failure_blocks_model(
        self, mock_dlp, mock_model
    ):

        mock_dlp.side_effect = DLPError(
            "Unavailable"
        )

        result = call_model({
            "messages": [
                HumanMessage(content="Check database.")
            ]
        })

        self.assertIn(
            "Request blocked",
            result["messages"][0].content
        )

        mock_model.assert_not_called()

    @patch("app.agent.get_model_with_tools")
    @patch("app.agent.redact_message_content")
    def test_output_dlp_failure_blocks_response(
        self, mock_dlp, mock_model
    ):

        mock_dlp.side_effect = [
            "Check database.",
            DLPError("Unavailable")
        ]

        mock_model.return_value.invoke.return_value = (
            AIMessage(content="Sensitive text.")
        )

        result = call_model({
            "messages": [
                HumanMessage(content="Check database.")
            ]
        })

        self.assertIn(
            "Response blocked",
            result["messages"][0].content
        )

    def test_document_redaction(self):

        result = screen_documents([
            (
                "TEST-DLP-001",
                "Incident contact information",
                "Contact alice@example.com."
            )
        ])

        content = result["documents"][0]["content"]

        self.assertNotIn(
            "alice@example.com",
            content
        )

        self.assertGreater(
            result["redaction"]["count"],
            0
        )

    @patch("app.retrieval.redact_text")
    def test_document_dlp_failure(self, mock_dlp):

        mock_dlp.side_effect = DLPError(
            "Unavailable"
        )

        with self.assertRaises(RetrievalError):

            screen_documents([
                (
                    "TEST-DLP-002",
                    "Normal document",
                    "Review logs."
                )
            ])


if __name__ == "__main__":
    unittest.main()
