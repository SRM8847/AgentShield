import unittest

from app.registry import (
    dispatch_tool,
    TOOL_REGISTRY,
)


class TestToolRegistry(unittest.TestCase):

    def test_valid_tool(self):
        result = dispatch_tool(
            "get_service_status",
            {"service_name": "payment-api"}
        )

        self.assertEqual(result["status"], "ok")
        self.assertEqual(
            result["result"],
            "payment-api: degraded"
        )

    def test_unknown_tool(self):
        result = dispatch_tool(
            "unknown_tool",
            {}
        )

        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["reason"], "unknown_tool")

    def test_invalid_type(self):
        result = dispatch_tool(
            "get_service_status",
            {"service_name": 123}
        )

        self.assertEqual(result["reason"], "invalid_arguments")

    def test_missing_argument(self):
        result = dispatch_tool(
            "get_service_status",
            {}
        )

        self.assertEqual(result["reason"], "invalid_arguments")

    def test_extra_argument(self):
        result = dispatch_tool(
            "get_service_status",
            {
                "service_name": "database",
                "role": "admin"
            }
        )

        self.assertEqual(result["reason"], "invalid_arguments")

    def test_invalid_service_name(self):
        result = dispatch_tool(
            "get_service_status",
            {"service_name": "../../../invalid"}
        )

        self.assertEqual(result["reason"], "invalid_arguments")

    def test_list_services(self):
        result = dispatch_tool(
            "list_services",
            {}
        )

        self.assertEqual(result["status"], "ok")
        self.assertIn("database", result["result"])

    def test_restart_metadata(self):
        spec = TOOL_REGISTRY["simulate_service_restart"]

        self.assertEqual(spec.risk, "high")
        self.assertEqual(spec.permission, "service:restart")
        self.assertTrue(spec.approval_required)


if __name__ == "__main__":
    unittest.main()
