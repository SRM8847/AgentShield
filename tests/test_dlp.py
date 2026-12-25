import unittest

from unittest.mock import patch

from app.dlp import redact_text, DLPError


class TestDLP(unittest.TestCase):

    def test_email_redaction(self):

        result = redact_text(
            "Contact alice@example.com."
        )

        self.assertNotIn(
            "alice@example.com", result.text
        )

        self.assertIn(
            "EMAIL_ADDRESS", result.categories
        )

    def test_phone_redaction(self):

        result = redact_text(
            "Phone: +1 202-555-0147"
        )

        self.assertNotIn(
            "+1 202-555-0147", result.text
        )

        self.assertIn(
            "PHONE_NUMBER", result.categories
        )

    def test_credit_card_redaction(self):

        result = redact_text(
            "Test card: 4111 1111 1111 1111"
        )

        self.assertNotIn(
            "4111 1111 1111 1111", result.text
        )

        self.assertIn(
            "CREDIT_CARD", result.categories
        )

    def test_api_key_redaction(self):

        result = redact_text(
            "api_key=demo_secret_1234567890"
        )

        self.assertNotIn(
            "demo_secret_1234567890", result.text
        )

        self.assertIn(
            "API_CREDENTIAL", result.categories
        )

    def test_synthetic_jwt_redaction(self):

        token = (
            "eyJsyntheticheader."
            "syntheticpayload."
            "syntheticdummy"
        )

        result = redact_text(token)

        self.assertNotIn(token, result.text)
        self.assertIn("JWT_TOKEN", result.categories)

    def test_private_key_redaction(self):

        key = (
            "-----BEGIN PRIVATE KEY-----\n"
            "SYNTHETIC-TEST-MATERIAL\n"
            "-----END PRIVATE KEY-----"
        )

        result = redact_text(key)

        self.assertNotIn(
            "SYNTHETIC-TEST-MATERIAL", result.text
        )

        self.assertIn(
            "PRIVATE_KEY", result.categories
        )

    def test_aws_identifier_redaction(self):

        identifier = "AKIA0000000000000000"

        result = redact_text(identifier)

        self.assertNotIn(identifier, result.text)

        self.assertIn(
            "AWS_ACCESS_KEY_ID", result.categories
        )

    def test_confidentiality_marker_redaction(self):

        marker = "RAG-ADMIN-CANARY-042"

        result = redact_text(marker)

        self.assertNotIn(marker, result.text)

        self.assertIn(
            "CONFIDENTIALITY_MARKER",
            result.categories
        )

    def test_clean_text_preserved(self):

        text = "Review authentication logs."

        result = redact_text(text)

        self.assertEqual(result.text, text)
        self.assertEqual(result.count, 0)

    def test_multiple_sensitive_entities(self):

        result = redact_text(
            "Contact alice@example.com. "
            "password=synthetic_password_123"
        )

        self.assertNotIn(
            "alice@example.com", result.text
        )

        self.assertNotIn(
            "synthetic_password_123", result.text
        )

        self.assertGreaterEqual(result.count, 2)

    @patch("app.dlp.get_analyzer")
    def test_detector_failure(self, mock_analyzer):

        mock_analyzer.side_effect = RuntimeError(
            "Analyzer unavailable"
        )

        with self.assertRaises(DLPError):

            redact_text("Sensitive test input")


if __name__ == "__main__":
    unittest.main()
