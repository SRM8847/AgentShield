import unittest

from pathlib import Path

from app.config import load_settings


class TestApplicationConfiguration(unittest.TestCase):

    def test_default_local_configuration(self):

        settings = load_settings(
            environ={},
            home="/home/test-user"
        )

        self.assertEqual(
            settings.gateway_url,
            "http://127.0.0.1:8000"
        )

        self.assertEqual(
            settings.database_port,
            55432
        )

        self.assertEqual(
            settings.config_dir,
            Path("/home/test-user/.config/agentshield")
        )

    def test_container_configuration_overrides(self):

        settings = load_settings(
            environ={
                "AGENTSHIELD_GATEWAY_URL":
                    "http://gateway:8000",
                "AGENTSHIELD_OLLAMA_URL":
                    "http://ollama:11434",
                "AGENTSHIELD_OPA_URL":
                    "http://opa:8181",
                "AGENTSHIELD_DB_HOST":
                    "postgres",
                "AGENTSHIELD_DB_PORT":
                    "5432",
                "AGENTSHIELD_CONFIG_DIR":
                    "/run/agentshield"
            }
        )

        self.assertEqual(
            settings.gateway_url,
            "http://gateway:8000"
        )

        self.assertEqual(
            settings.embedding_url,
            "http://ollama:11434/api/embed"
        )

        self.assertEqual(
            settings.database_host,
            "postgres"
        )

        self.assertEqual(
            settings.database_port,
            5432
        )

    def test_policy_endpoint_constructed_correctly(self):

        settings = load_settings(
            environ={
                "AGENTSHIELD_OPA_URL":
                    "http://opa:8181/"
            }
        )

        self.assertEqual(
            settings.opa_decision_url,
            "http://opa:8181/v1/data/agentshield/authz/decision"
        )

    def test_invalid_gateway_protocol_rejected(self):

        with self.assertRaises(ValueError):

            load_settings(
                environ={
                    "AGENTSHIELD_GATEWAY_URL":
                        "file:///etc/passwd"
                }
            )

    def test_credentials_in_url_rejected(self):

        with self.assertRaises(ValueError):

            load_settings(
                environ={
                    "AGENTSHIELD_OLLAMA_URL":
                        "http://test:synthetic-password@ollama:11434"
                }
            )

    def test_invalid_database_port_rejected(self):

        for port in ("0", "65536", "invalid"):

            with self.subTest(port=port):

                with self.assertRaises(ValueError):

                    load_settings(
                        environ={
                            "AGENTSHIELD_DB_PORT": port
                        }
                    )

    def test_invalid_database_host_rejected(self):

        with self.assertRaises(ValueError):

            load_settings(
                environ={
                    "AGENTSHIELD_DB_HOST":
                        "http://postgres:5432"
                }
            )

    def test_relative_credential_directory_rejected(self):

        with self.assertRaises(ValueError):

            load_settings(
                environ={
                    "AGENTSHIELD_CONFIG_DIR":
                        "relative/credentials"
                }
            )


if __name__ == "__main__":
    unittest.main()
